"""B3 fixed income reference prices and rates (``RF{yymmdd}.ex_``).

One record per instrument (the fixed income ETF tickers), ``;``-delimited, in a self-extracting
``.ex_`` (ZIP > ``MZ`` stub with a ZIP appended > text; the stub is **never executed**). The first
line is a header record carrying only the file date (``20261204``).

B3 publishes no layout document for this file, so **every column is inferred** from the data
(real ``RF261204`` and ``RF261208``) and carries the ``INFERIDO_`` prefix; none is in B3's
layout. Evidence: the maturity (``20500815``) is exactly 8655 calendar days after 2026-12-04,
which fixes both day counts; the unit price is a price per quota; the three rates were constant
``1.0`` in both captures. Prices and rates are exact :class:`~decimal.Decimal`.
"""

from __future__ import annotations

import csv
from datetime import datetime
import io
from pathlib import Path
import zipfile

from opendata_b3._internal.config.contracts.search_trading_session.fixed_income import FIXED_INCOME
from opendata_b3._internal.utils.zip_extractor import extract_member_to_memory
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


class FixedIncomeReader(_BasePregaoReader):
    """Reader for the fixed income reference prices file of a trading session."""

    str_source_key = "fixed_income"
    cls_contract = FIXED_INCOME
    dict_dtypes = {
        "INFERIDO_CODIGO_ATIVO": "string",
        "INFERIDO_PRAZO_DIAS_UTEIS": "Int64",
        "INFERIDO_PRAZO_DIAS_CORRIDOS": "Int64",
    }
    list_date_cols = ("INFERIDO_DATA_ARQUIVO", "INFERIDO_DATA_VENCIMENTO")
    list_decimal_cols = (
        "INFERIDO_PRECO_UNITARIO",
        "INFERIDO_TAXA_COMPRA",
        "INFERIDO_TAXA_VENDA",
        "INFERIDO_TAXA_INDICATIVA",
    )

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=RF{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=RF{self.date_ref:%y%m%d}.ex_"

    def locate_table(self, path_download: Path) -> Path:
        """Unwrap the ``.ex_`` in memory and write a headered CSV beside the download.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded ZIP holding the self-extracting member.

        Returns
        -------
        pathlib.Path
            A UTF-8 CSV whose first column repeats the header record's date on every row.

        Raises
        ------
        ValueError
            If the archive is not ZIP > ZIP > one text member, the first line is not an
            8-digit date, or a record does not have 8 fields.
        """
        with zipfile.ZipFile(path_download) as zip_outer:
            list_outer = zip_outer.namelist()
        if len(list_outer) != 1:
            raise ValueError(f"expected one member in {path_download.name}, got {list_outer}")
        bytes_exe = extract_member_to_memory(path_download, str_member=list_outer[0])
        with zipfile.ZipFile(io.BytesIO(bytes_exe)) as zip_inner:  # MZ stub skipped, never run
            list_inner = zip_inner.namelist()
            if len(list_inner) != 1:
                raise ValueError(f"expected one text member in {list_outer[0]}, got {list_inner}")
            str_text = zip_inner.read(list_inner[0]).decode("latin-1")
        list_lines = [s.removesuffix("\r") for s in str_text.split("\n") if s.strip()]
        try:
            str_file_date = datetime.strptime(list_lines[0].strip(), "%Y%m%d").date().isoformat()
        except (IndexError, ValueError) as err:
            raise ValueError("first line is not a YYYYMMDD file date") from err
        list_cols = list(self.cls_contract.tuple_required)
        int_fields = len(list_cols) - 1
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(list_cols)
            for int_row, str_line in enumerate(list_lines[1:], start=2):
                list_fields = str_line.split(";")
                if len(list_fields) != int_fields:
                    raise ValueError(
                        f"line {int_row}: {len(list_fields)} fields, expected {int_fields}"
                    )
                str_maturity = datetime.strptime(list_fields[1], "%Y%m%d").date().isoformat()
                writer.writerow([str_file_date, list_fields[0], str_maturity, *list_fields[2:]])
        return path_csv
