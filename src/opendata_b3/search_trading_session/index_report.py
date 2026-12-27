"""Pesquisa por Pregão index report — ``IR{yymmdd}.zip`` (BVBG.087.01).

B3's end-of-day index file, laid out by the *Catálogo de Mensagens e Arquivos — Preços e Índices*
v1.3 (07/10/2021, message ``bvmf.218.01``). Its one ``<IndxRpt>`` holds three kinds of sibling
record, and this reader stacks them into one frame distinguished by ``BLK_NM``:

- ``IndxInf`` — an index: OHLC, average, closing, settlement and index value, oscillation, the
  description and the count of rising/falling/stable constituents;
- ``IOPVInf`` — an ETF's indicative optimized portfolio value (same price fields, no description);
- ``BDRInf`` — a BDR's reference price (``REF_PRIC``).

A column a block does not declare is null on that block's rows. Every amount's currency travels in
a companion ``<COL>_CCY`` column, because ISO-20022 carries it as an attribute of the amount.

The download, the nested ZIP and the choice among snapshots are inherited from
:class:`~opendata_b3.search_trading_session._base_instruments_file_reader._BaseInstrumentsFileReader`
(the IR archive has the same envelope, and its ``BizGrpDtls/CreDtAndTm`` header is read the same
way). The base's instrument projection is unused; ``read`` is replaced because this message has
three row tags and declares a message count (``TtlNbOfMsg`` = 1) that is not a record count — a
truncated file fails at the XML parser instead, since it cannot close its elements.

``_BLOCKS``: The three repeating blocks of <IndxRpt>, in catalog order (items 2.0, 3.0, 4.0).

``_AMOUNTS``: Amounts whose currency is an attribute of the element (every one carries Ccy="BRL"
live).

``_PATHS``: Column -> alternative block-relative paths. IndxInf nests the security fields under
SctyInf, IOPVInf and BDRInf hold them directly (and IndxInf's SttlmVal sits outside SctyInf), so
each column lists both spellings and the first that resolves wins.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from opendata_b3._internal.config.contracts.search_trading_session.index_report import INDEX_REPORT
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.dtypes import convert_columns
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.xml_reader import XmlLayout, read_xml
from opendata_b3.search_trading_session._base_instruments_file_reader import (
    _DISTRIBUTION_NAME,
    _BaseInstrumentsFileReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


_BLOCKS: tuple[str, ...] = ("IndxInf", "IOPVInf", "BDRInf")

_AMOUNTS: dict[str, str] = {
    "OPNG_PRIC": "OpngPric",
    "MIN_PRIC": "MinPric",
    "MAX_PRIC": "MaxPric",
    "TRAD_AVRG_PRIC": "TradAvrgPric",
    "PRVS_DAY_CLSG_PRIC": "PrvsDayClsgPric",
    "CLSG_PRIC": "ClsgPric",
    "INDX_VAL": "IndxVal",
    "STTLM_VAL": "SttlmVal",
    "REF_PRIC": "RefPric",
}

_PATHS: dict[str, tuple[str, ...]] = {
    "TCKR_SYMB": ("SctyInf/SctyId/TckrSymb", "SctyId/TckrSymb"),
    "OTHR_ID": ("SctyInf/FinInstrmId/OthrId/Id", "FinInstrmId/OthrId/Id"),
    "OTHR_ID_TP": ("SctyInf/FinInstrmId/OthrId/Tp/Prtry", "FinInstrmId/OthrId/Tp/Prtry"),
    "MKT_IDR_CD": ("SctyInf/FinInstrmId/PlcOfListg/MktIdrCd", "FinInstrmId/PlcOfListg/MktIdrCd"),
    "OSCN_VAL": ("SctyInf/OscnVal", "OscnVal"),
    "ASST_DESC": ("AsstDesc",),
    "RSNG_SHRS_NB": ("RsngShrsNb",),
    "FLNG_SHRS_NB": ("FlngShrsNb",),
    "STBL_SHRS_NB": ("StblShrsNb",),
}
for _str_col, _str_tag in _AMOUNTS.items():
    _PATHS[_str_col] = (f"SctyInf/{_str_tag}", _str_tag)
    _PATHS[f"{_str_col}_CCY"] = (f"SctyInf/{_str_tag}/@Ccy", f"{_str_tag}/@Ccy")

_DECIMAL_COLS: tuple[str, ...] = (
    *_AMOUNTS,
    "OSCN_VAL",
    "RSNG_SHRS_NB",
    "FLNG_SHRS_NB",
    "STBL_SHRS_NB",
)


@type_checker
def _require_records(df_all: pd.DataFrame, *, str_name: str) -> None:
    """Refuse a file without any record block.

    Parameters
    ----------
    df_all : pandas.DataFrame
        The stacked rows.
    str_name : str
        The XML's name.

    Raises
    ------
    ValueError
        If it is empty.
    """
    if df_all.empty:
        raise ValueError(
            f"{str_name} holds no IndxInf, IOPVInf or BDRInf record "
            "(the catalog declares each block [1..*])"
        )


class IndexReportReader(_BaseInstrumentsFileReader):
    """Reader for B3's end-of-day index report (BVBG.087.01).

    Downloads ``IR{yymmdd}.zip``, reads the ``IndxInf``, ``IOPVInf`` and ``BDRInf`` records of its
    ``IndexReport`` message into one typed frame (``BLK_NM`` names the block), validates it
    against ``INDEX_REPORT`` and stamps provenance. No persistence.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip`` (the datalake's bronze layer).
        ``None`` (default) uses a temporary directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download; ``None`` uses the seam's own default.
    """

    str_source_key = "index_report"
    cls_contract = INDEX_REPORT
    dict_common_paths = {}  # noqa: RUF012 - never mutated; the report-level date is a scalar here
    list_date_cols = ("TRAD_DT",)
    list_decimal_cols = _DECIMAL_COLS

    def build_url(self) -> str:
        """Return the ``IR{yymmdd}.zip`` download URL for :attr:`date_ref`.

        Returns
        -------
        str
            The Pesquisa por Pregão download URL for the session's index report.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=IR{self.date_ref:%y%m%d}.zip"

    @property
    def dict_paths(self) -> dict[str, tuple[str, ...]]:
        """The column → alternative-paths map, relative to a block record.

        Returns
        -------
        dict of {str: tuple of str}
            The map ``read_xml`` flattens each block with; the report date is a scalar, not here.
        """
        return dict(_PATHS)

    def read(self) -> pd.DataFrame:
        """Fetch the report and return its three blocks stacked into one typed frame.

        Returns
        -------
        pd.DataFrame
            One row per ``IndxInf`` / ``IOPVInf`` / ``BDRInf`` record, ``BLK_NM`` first, with
            provenance columns appended.

        Raises
        ------
        ContractError
            When a block's frame violates :attr:`cls_contract`.
        ValueError
            When the archive holds no XML member or a snapshot does not declare ``CreDtAndTm``.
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
            df_all = self._read_blocks(path_xml)
            return stamp_provenance(
                df_all,
                str_url=str_url,
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifact(path_download),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )

    def _read_blocks(self, path_xml: Path) -> pd.DataFrame:
        """Read the three record blocks and stack them.

        ``concat`` pads a block's missing column with float NaN (or an all-float column when a
        whole block is absent), so the one null marker ``apply_dtypes`` uses for Decimal is
        restored.

        Parameters
        ----------
        path_xml : pathlib.Path
            The XML.

        Returns
        -------
        pandas.DataFrame
            The stacked rows.
        """
        df_all = pd.concat(
            [self._read_block(path_xml, str_block=str_block) for str_block in _BLOCKS],
            ignore_index=True,
        )
        _require_records(df_all, str_name=path_xml.name)
        convert_columns(
            df_all,
            list_cols=list(self.list_decimal_cols),
            fn_convert=lambda series: series.astype(object).map(
                lambda val: pd.NA if pd.isna(val) else val
            ),
        )
        return df_all

    def _read_block(self, path_xml: Path, *, str_block: str) -> pd.DataFrame:
        """Read one record block, labelled in ``BLK_NM``.

        Parameters
        ----------
        path_xml : pathlib.Path
            The XML.
        str_block : str
            The record tag.

        Returns
        -------
        pandas.DataFrame
            The rows.
        """
        df_block = read_xml(
            path_xml,
            cls_layout=XmlLayout(
                str_row_tag=str_block,
                dict_paths=self.dict_paths,
                dict_scalars={"TRAD_DT": "TradDt/Dt"},
            ),
            dict_dtypes=self.dict_dtypes,
            cls_contract=self.cls_contract,
            list_date_cols=self.list_all_date_cols,
            list_decimal_cols=self.list_decimal_cols,
        )
        df_block.insert(0, "BLK_NM", pd.Series(str_block, index=df_block.index, dtype="string"))
        return df_block
