"""B3 securities market — government securities reference prices (``PU{yymmdd}.ex_``).

One record per government security (LTN, LFT, NTN-B, NTN-F, NTN-C) and maturity, with the
market value in PU (unit price), the PU under the stress scenario and the market PU for D+1,
all with 8 decimals as exact :class:`~decimal.Decimal`. Columns carry the field labels of B3's
``PUWEB.xls`` layout document.
"""

from __future__ import annotations

import csv
from pathlib import Path

from opendata_b3._internal.config.contracts.search_trading_session.securities_market_government_securities_prices import (  # noqa: E501
    SECURITIES_MARKET_GOVERNMENT_SECURITIES_PRICES,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import read_wrapped_text_member
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_HEADER_RECORD_TYPE = "01"
_PRICE_RECORD_TYPE = "02"
_COLUMNS: tuple[str, ...] = SECURITIES_MARKET_GOVERNMENT_SECURITIES_PRICES.tuple_required


@type_checker
def _require_header_record(list_lines: list[str], *, str_name: str) -> None:
    """Refuse a file whose first record is not the header.

    Parameters
    ----------
    list_lines : list of str
        Non-blank lines.
    str_name : str
        The member.

    Raises
    ------
    ValueError
        If it is not.
    """
    if not list_lines or list_lines[0].split(";")[0] != _HEADER_RECORD_TYPE:
        raise ValueError(f"{str_name}: first record is not the '01' header")


@type_checker
def _require_session(str_header: str, *, str_session: str) -> None:
    """Refuse a header of another session.

    Parameters
    ----------
    str_header : str
        The first record.
    str_session : str
        ``YYYYMMDD`` asked for.

    Raises
    ------
    ValueError
        If it names another.
    """
    if str_header.split(";")[1:2] != [str_session]:
        raise ValueError(f"header {str_header!r} is not for session {str_session}")


@type_checker
def _require_prices(list_lines: list[str], *, str_name: str) -> None:
    """Refuse a header with no price record.

    Parameters
    ----------
    list_lines : list of str
        Non-blank lines.
    str_name : str
        The member.

    Raises
    ------
    ValueError
        If there is only the header.
    """
    if len(list_lines) == 1:
        raise ValueError(f"{str_name} has a header and no price record")


@type_checker
def _price_cells(str_line: str, *, int_row: int) -> list[str]:
    """Split one price record.

    Parameters
    ----------
    str_line : str
        The line.
    int_row : int
        Its number.

    Returns
    -------
    list of str
        The cells, stripped.

    Raises
    ------
    ValueError
        If it is not a price record of the right width.
    """
    list_cells = [str_cell.strip() for str_cell in str_line.split(";")]
    if list_cells[0] != _PRICE_RECORD_TYPE or len(list_cells) != len(_COLUMNS):
        raise ValueError(
            f"line {int_row}: expected a '02' record with {len(_COLUMNS)} fields, got {str_line!r}"
        )
    return list_cells


class SecuritiesMarketGovernmentSecuritiesPricesReader(_BasePregaoReader):
    """Reader for the government securities reference prices file of a trading session.

    The download is a ZIP holding one ``.ex_`` self-extracting member (a DOS ``MZ`` stub with a
    ZIP appended); it is opened as a ZIP in memory and **never executed**. Inside sits one
    ``;``-delimited text member (``PUWEB.txt``): a header record (``01``) followed by one
    ``02`` record per security.
    """

    str_source_key = "securities_market_government_securities_prices"
    cls_contract = SECURITIES_MARKET_GOVERNMENT_SECURITIES_PRICES
    dict_dtypes = {
        "TIPO_DE_REGISTRO": "string",
        "CODIGO_DO_TITULO": "string",
        "DESCRICAO_DO_TITULO": "string",
    }
    list_date_cols = ("DATA_DE_EMISSAO_DO_TITULO", "DATA_DE_VENCIMENTO_DO_TITULO")
    list_decimal_cols = (
        "VALOR_DE_MERCADO_EM_PU",
        "VALOR_DO_PU_EM_CENARIO_DE_ESTRESSE",
        "VALOR_DE_MERCADO_EM_PU_PARA_D_MAIS_1",
    )

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=PU{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=PU{self.date_ref:%y%m%d}.ex_"

    def locate_table(self, path_download: Path) -> Path:
        """Unwrap the ``.ex_`` and write its price records as a CSV beside the download.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded ZIP holding the self-extracting member.

        Returns
        -------
        pathlib.Path
            A UTF-8 CSV (header + one line per ``02`` record) ready for ``read_table``.

        Raises
        ------
        ValueError
            If the archive layout is not the one described in the class docstring, the first
            record is not the ``01`` header of :attr:`date_ref`, there is no price record, or a
            price record is not ``02`` with the 8 fields of the layout.
        """
        str_name, str_text = read_wrapped_text_member(path_download, str_encoding="latin-1")
        list_lines = [str_line for str_line in str_text.splitlines() if str_line.strip()]
        self._require_header(list_lines, str_name=str_name)
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(_COLUMNS)
            writer.writerows(
                _price_cells(str_line, int_row=int_row)
                for int_row, str_line in enumerate(list_lines[1:], start=2)
            )
        return path_csv

    def _require_header(self, list_lines: list[str], *, str_name: str) -> None:
        """Refuse a file without the session's header and at least one price.

        Parameters
        ----------
        list_lines : list of str
            Non-blank lines.
        str_name : str
            The member.
        """
        _require_header_record(list_lines, str_name=str_name)
        _require_session(list_lines[0], str_session=f"{self.date_ref:%Y%m%d}")
        _require_prices(list_lines, str_name=str_name)
