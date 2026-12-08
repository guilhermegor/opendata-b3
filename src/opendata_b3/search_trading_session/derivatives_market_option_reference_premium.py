"""B3 derivatives market — option reference premium (``PE{yymmdd}.ex_``).

One record per option authorised for trading: its theoretical (reference) premium. Names follow
B3's layout document ``Premio.xls`` (``PS/PR/D105/0199``), in Portuguese. The live file differs
from that document, which describes a 68-character fixed-width record: it is ``;``-delimited, has
no header, and its first line holds only the reference date (``AAAAMMDD``). Each following line is
``série;C|V;A|E;vencimento;exercício;prêmio;volatilidade``. Measured on ``PE261204`` (63,678
options, 2026-12-04), the series field carries the whole option ticker (``A1MDA315``), not the
document's 4 characters; the document's transaction, market-type, commodity-code and
decimal-places fields are absent, and the reference date moves from the record to the first line.

``INFERIDO_VOLATILIDADE`` is **not** in any B3 layout. Evidence: always non-negative with 11
decimals (0.0 to 182.4 on that file; half of the zeros sit on options at the 0.01 premium floor)
and the order of magnitude of an annualised volatility in percent. The reading is unconfirmed.

The download is a ZIP around a self-extracting ``.ex_`` (an ``MZ`` stub with a ZIP appended); the
reader opens it in memory and never executes it. Prices stay exact :class:`~decimal.Decimal`.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io
from pathlib import Path
import zipfile

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_option_reference_premium import (  # noqa: E501
    DERIVATIVES_MARKET_OPTION_REFERENCE_PREMIUM,
)
from opendata_b3._internal.utils.zip_extractor import extract_member_to_memory
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_LIST_FIELDS: tuple[str, ...] = (
    "SERIE_OPCOES",
    "INDICADOR_TIPO_OPCAO",
    "TIPO_OPCAO",
    "DATA_VENCIMENTO_CONTRATO",
    "PRECO_EXERCICIO_OPCOES",
    "PRECO_REFERENCIA_OPCAO",
    "INFERIDO_VOLATILIDADE",
)


class DerivativesMarketOptionReferencePremiumReader(_BasePregaoReader):
    """Reader for the option reference premium file of a trading session."""

    str_source_key = "derivatives_market_option_reference_premium"
    cls_contract = DERIVATIVES_MARKET_OPTION_REFERENCE_PREMIUM
    dict_dtypes = {
        "SERIE_OPCOES": "string",
        "INDICADOR_TIPO_OPCAO": "string",
        "TIPO_OPCAO": "string",
    }
    list_date_cols = ("DATA_REFERENCIA", "DATA_VENCIMENTO_CONTRATO")
    list_decimal_cols = (
        "PRECO_EXERCICIO_OPCOES",
        "PRECO_REFERENCIA_OPCAO",
        "INFERIDO_VOLATILIDADE",
    )

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=PE{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=PE{self.date_ref:%y%m%d}.ex_"

    def locate_table(self, path_download: Path) -> Path:
        """Unwrap the ``.ex_`` and write the options as a headered CSV beside the download.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded ZIP holding the self-extracting member.

        Returns
        -------
        pathlib.Path
            A CSV with ``DATA_REFERENCIA`` (the first line of the text) on every row.

        Raises
        ------
        ValueError
            If the archive is not ZIP > one ``.ex_`` > ZIP > one text, the first line is not a
            ``AAAAMMDD`` date, or a record does not have seven fields.
        """
        with zipfile.ZipFile(path_download) as zip_outer:
            list_outer = zip_outer.namelist()
        if len(list_outer) != 1:
            raise ValueError(f"expected one member in {path_download.name}, got {list_outer}")
        bytes_exe = extract_member_to_memory(path_download, list_outer[0])
        with zipfile.ZipFile(io.BytesIO(bytes_exe)) as zip_inner:  # MZ stub skipped, never run
            list_inner = zip_inner.namelist()
            if len(list_inner) != 1:
                raise ValueError(f"expected one text member in {list_outer[0]}, got {list_inner}")
            str_text = zip_inner.read(list_inner[0]).decode("latin-1")
        # Only LF ends a record (str.splitlines would also cut on \x85 and  ).
        list_lines = [s.removesuffix("\r") for s in str_text.split("\n") if s.strip()]
        if not list_lines:
            raise ValueError(f"{list_inner[0]} is empty")
        str_date = datetime.strptime(list_lines[0], "%Y%m%d").date().isoformat()
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(["DATA_REFERENCIA", *_LIST_FIELDS])
            for int_line, str_line in enumerate(list_lines[1:], start=2):
                list_cells = str_line.split(";")
                if len(list_cells) != len(_LIST_FIELDS):
                    raise ValueError(
                        f"line {int_line}: {len(list_cells)} fields, layout needs "
                        f"{len(_LIST_FIELDS)}"
                    )
                writer.writerow([str_date, *list_cells])
        return path_csv
