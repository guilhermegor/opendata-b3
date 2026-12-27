"""Shared lifecycle for B3's ISO-20022 tariff (fee) files in the Pesquisa por Pregão.

``DI`` (BVBG.044.01), ``UN`` (BVBG.043.01) and ``VA`` (BVBG.024.01) are one XML message each, with
one repeating record element (``FeeInstrmInf`` or ``FeeInf``) and a few file-level scalars (report
date, application period). They reuse the download, the archive walk and the snapshot choice of
:class:`~opendata_b3.search_trading_session._base_instruments_file_reader._BaseInstrumentsFileReader`
and replace only ``read``: the header's ``TtlNbOfMsg`` counts messages (always 1), not records, so
the base's declared-count check does not apply, and a record-less file must fail explicitly —
``UN``, ``VA`` and ``TX`` are monthly, and any other date yields an empty 22-byte ZIP.

Money travels as ``Decimal`` plus a companion ``<COL>_CCY`` column, because ISO-20022 carries the
currency as an attribute of the amount.
"""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.xml_reader import XmlLayout, read_xml
from opendata_b3.search_trading_session._base_instruments_file_reader import (
    _DISTRIBUTION_NAME,
    _BaseInstrumentsFileReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class _BaseFeeFileReader(_BaseInstrumentsFileReader):
    """Template-method base for the tariff files; a subclass declares its record and columns.

    Attributes
    ----------
    str_file_code : str
        Two-letter file code in ``{code}{yymmdd}.zip`` (``"DI"``, ``"UN"``, ``"VA"``).
    str_row_tag : str
        Local name of the repeating record element.
    dict_scalars : mapping of {str: str}
        File-level columns, each a path whose first segment is the element that carries it.
    """

    bool_abstract_base = True
    str_file_code: str
    str_row_tag: str
    dict_scalars: Mapping[str, str] = {}  # noqa: RUF012 - never mutated
    dict_common_paths: Mapping[str, str] = {}  # noqa: RUF012 - report-level fields are scalars

    @property
    def dict_dtypes(self) -> dict[str, str]:
        """The dtype map, adding the file-level scalar columns to the base's.

        Returns
        -------
        dict of {str: str}
            Column → dtype string; scalars that are not dates stay source text.
        """
        set_typed = {*self.list_all_date_cols, *self.list_decimal_cols}
        return {
            **super().dict_dtypes,
            **{str_col: "str" for str_col in self.dict_scalars if str_col not in set_typed},
        }

    def build_url(self) -> str:
        """Return the ``{code}{yymmdd}.zip`` download URL for :attr:`date_ref`.

        Returns
        -------
        str
            The Pesquisa por Pregão download URL for the session's file.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist={self.str_file_code}{self.date_ref:%y%m%d}.zip"

    def read(self) -> pd.DataFrame:
        """Fetch the file and return one typed row per record, with provenance appended.

        Returns
        -------
        pd.DataFrame
            One row per record, validated against :attr:`cls_contract`.

        Raises
        ------
        ContractError
            When the frame violates :attr:`cls_contract`.
        ValueError
            When the archive holds no XML (a date outside the file's publication calendar) or
            the XML holds no record.
        """
        str_url = self.build_url()
        with raw_workspace(self.path_raw) as path_dir:
            path_download = http_downloader.downloader_for(self._cls_retry_policy)(
                str_url, path_dest=path_dir / http_downloader.url_filename(str_url)
            )
            self._cls_logger.log_message(
                f"downloaded {self.str_source_key} from {str_url}", str_level="info"
            )
            path_xml = self._locate_xml(path_download, path_dir=path_dir)
            df_typed = read_xml(
                path_xml,
                cls_layout=XmlLayout(
                    str_row_tag=self.str_row_tag,
                    dict_paths=self.dict_paths,
                    dict_scalars=self.dict_scalars,
                ),
                dict_dtypes=self.dict_dtypes,
                cls_contract=self.cls_contract,
                list_date_cols=self.list_all_date_cols,
                list_decimal_cols=self.list_decimal_cols,
            )
            if df_typed.empty:
                raise ValueError(f"{path_xml.name} holds no {self.str_row_tag} record")
            return stamp_provenance(
                df_typed,
                str_url=str_url,
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifact(path_download),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )
