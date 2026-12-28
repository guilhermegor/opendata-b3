"""B3 equities market — option reference premiums (``PE{yymmdd}.ex_``).

One record per equity or BDR option authorised for trading: its theoretical (reference) premium.
Names follow B3's layout document ``Premio-de-Acoes.xlsx`` ("Layout Mercado de Ações - Prêmio de
Referência para Opções de Ações"), in Portuguese: a header line with the file's generation date
(``AAAAMMDD``), then ``;``-delimited records ``código da opção;tipo (C|V);modelo (A|E);vencimento;
preço de exercício;prêmio de referência;volatilidade por preço de exercício``. Not to be confused
with the derivatives file ``RE{yymmdd}.ex_`` (``Premio.xls``, fixed-width), which has its own
reader.
Measured on ``PE261204`` (63,678 options, 2026-12-04) the file matches the document; volatility
ranges from 0.0 to 182.4 with 11 decimals (stpstone reads it as implied volatility, context only).

The download is a ZIP around a self-extracting ``.ex_`` (an ``MZ`` stub with a ZIP appended); the
reader opens it in memory and never executes it. Prices stay exact :class:`~decimal.Decimal`.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from opendata_b3._internal.config.contracts.search_trading_session.equities_option_reference_premiums import (  # noqa: E501
    EQUITIES_OPTION_REFERENCE_PREMIUMS,
)
from opendata_b3._internal.utils.text import lf_lines
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import read_wrapped_text_member
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_LIST_FIELDS: tuple[str, ...] = (
    "CODIGO_DA_OPCAO",
    "TIPO_DE_OPCAO",
    "MODELO_DE_OPCAO",
    "DATA_DE_VENCIMENTO",
    "PRECO_DE_EXERCICIO",
    "PREMIO_DE_REFERENCIA",
    "VOLATILIDADE_POR_PRECO_DE_EXERCICIO",
)


@type_checker
def _require_lines(list_lines: list[str], *, str_name: str) -> None:
    """Refuse an empty file.

    Parameters
    ----------
    list_lines : list of str
        Non-blank lines.
    str_name : str
        The member.

    Raises
    ------
    ValueError
        If there is none.
    """
    if not list_lines:
        raise ValueError(f"{str_name} is empty")


@type_checker
def _require_date_width(str_line: str) -> None:
    """Refuse a first line that is not eight characters: ``strptime`` alone reads ``2026111``.

    Parameters
    ----------
    str_line : str
        The first line.

    Raises
    ------
    ValueError
        If the width differs.
    """
    if len(str_line) != len("AAAAMMDD"):
        raise ValueError(f"first line does not match AAAAMMDD: {str_line!r}")


@type_checker
def _require_options(list_lines: list[str], *, str_name: str) -> None:
    """Refuse a date line with no option.

    Parameters
    ----------
    list_lines : list of str
        Non-blank lines.
    str_name : str
        The member.

    Raises
    ------
    ValueError
        If there is only the date.
    """
    if len(list_lines) == 1:
        raise ValueError(f"{str_name} has a date line and no option")


@type_checker
def _file_date(list_lines: list[str], *, str_name: str) -> str:
    """Return the ISO generation date from the first line, refusing a file without options.

    Parameters
    ----------
    list_lines : list of str
        Non-blank lines.
    str_name : str
        The member.

    Returns
    -------
    str
        The ISO date.
    """
    _require_lines(list_lines, str_name=str_name)
    _require_date_width(list_lines[0])
    str_date = datetime.strptime(list_lines[0], "%Y%m%d").date().isoformat()
    _require_options(list_lines, str_name=str_name)
    return str_date


@type_checker
def _option_cells(str_line: str, *, int_line: int) -> list[str]:
    """Split one option line.

    Parameters
    ----------
    str_line : str
        The line.
    int_line : int
        Its number.

    Returns
    -------
    list of str
        The cells.

    Raises
    ------
    ValueError
        If the width differs.
    """
    list_cells = str_line.split(";")
    if len(list_cells) != len(_LIST_FIELDS):
        raise ValueError(
            f"line {int_line}: {len(list_cells)} fields, layout needs {len(_LIST_FIELDS)}"
        )
    return list_cells


class EquitiesOptionReferencePremiumsReader(_BasePregaoReader):
    """Reader for the equities option reference premiums file of a trading session."""

    str_source_key = "equities_option_reference_premiums"
    cls_contract = EQUITIES_OPTION_REFERENCE_PREMIUMS
    dict_dtypes = {
        "CODIGO_DA_OPCAO": "string",
        "TIPO_DE_OPCAO": "string",
        "MODELO_DE_OPCAO": "string",
    }
    list_date_cols = ("DATA_DE_GERACAO_DO_ARQUIVO", "DATA_DE_VENCIMENTO")
    list_decimal_cols = (
        "PRECO_DE_EXERCICIO",
        "PREMIO_DE_REFERENCIA",
        "VOLATILIDADE_POR_PRECO_DE_EXERCICIO",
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
            A CSV with ``DATA_DE_GERACAO_DO_ARQUIVO`` (the first line of the text) on every row.

        Raises
        ------
        ValueError
            If the archive is not ZIP > one ``.ex_`` > ZIP > one text, the first line is not a
            ``AAAAMMDD`` date, no option follows it, or a record does not have seven fields.
        """
        str_name, str_text = read_wrapped_text_member(path_download, str_encoding="latin-1")
        list_lines = lf_lines(str_text)
        str_date = _file_date(list_lines, str_name=str_name)
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(["DATA_DE_GERACAO_DO_ARQUIVO", *_LIST_FIELDS])
            writer.writerows(
                [str_date, *_option_cells(str_line, int_line=int_line)]
                for int_line, str_line in enumerate(list_lines[1:], start=2)
            )
        return path_csv
