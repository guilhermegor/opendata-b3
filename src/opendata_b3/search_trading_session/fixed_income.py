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
from pathlib import Path

from opendata_b3._internal.config.contracts.search_trading_session.fixed_income import FIXED_INCOME
from opendata_b3._internal.utils.text import lf_lines
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import read_wrapped_text_member
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


@type_checker
def _file_date(list_lines: list[str]) -> str:
    """Return the ISO date of the first line.

    Parameters
    ----------
    list_lines : list of str
        Non-blank lines.

    Returns
    -------
    str
        The ISO date.

    Raises
    ------
    ValueError
        If the first line is not a ``YYYYMMDD`` date.
    """
    try:
        return datetime.strptime(list_lines[0].strip(), "%Y%m%d").date().isoformat()
    except (IndexError, ValueError) as err:
        raise ValueError("first line is not a YYYYMMDD file date") from err


@type_checker
def _bond_row(str_line: str, *, int_row: int, int_fields: int, str_file_date: str) -> list[str]:
    """Split one record and write its maturity as ISO, after the file date.

    Parameters
    ----------
    str_line : str
        The line.
    int_row : int
        Its number.
    int_fields : int
        Expected number of fields.
    str_file_date : str
        The file's date.

    Returns
    -------
    list of str
        The row.

    Raises
    ------
    ValueError
        If the width differs or the maturity is not a date.
    """
    list_fields = str_line.split(";")
    if len(list_fields) != int_fields:
        raise ValueError(f"line {int_row}: {len(list_fields)} fields, expected {int_fields}")
    str_maturity = datetime.strptime(list_fields[1], "%Y%m%d").date().isoformat()
    return [str_file_date, list_fields[0], str_maturity, *list_fields[2:]]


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
        _, str_text = read_wrapped_text_member(path_download, str_encoding="latin-1")
        list_lines = lf_lines(str_text)
        str_file_date = _file_date(list_lines)
        list_cols = list(self.cls_contract.tuple_required)
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(list_cols)
            writer.writerows(
                _bond_row(
                    str_line,
                    int_row=int_row,
                    int_fields=len(list_cols) - 1,
                    str_file_date=str_file_date,
                )
                for int_row, str_line in enumerate(list_lines[1:], start=2)
            )
        return path_csv
