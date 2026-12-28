"""Shared reader for the Pesquisa por Pregão datasets served as fixed-width ``.ex_`` files.

A handful of trading-session downloads (``TS{yymmdd}.ex_`` and its siblings) are not a ZIP of
spreadsheets but a **self-extracting archive** around a fixed-width text file. Measured on a real
``TS261204.ex_``, the layers are:

1. the download is an ordinary ZIP holding one member, ``TS261204.ex_``;
2. that member starts with a DOS ``MZ`` executable stub, with a ZIP appended behind it — the
   standard library reads it as a ZIP because ``zipfile`` finds the central directory from the end
   of the file, so the stub is skipped and **never executed**;
3. inside sits one text member (``TaxaSwap.txt``): one record per line, every field at the
   positions B3's layout document gives, no delimiter and no header.

:class:`_BasePregaoFixedWidthReader` does that unwrapping and slicing **once**, then hands the
rows to the existing ``read_table`` seam as a CSV, so contract enforcement, dtypes and provenance
stay in :class:`_BasePregaoReader`. A concrete reader declares only the layout::

    class SwapMarketRatesReader(_BasePregaoFixedWidthReader):
        str_source_key = "derivatives_market_swap_market_rates"
        cls_contract = DERIVATIVES_MARKET_SWAP_MARKET_RATES
        dict_dtypes = {"CODIGO_DA_TAXA": "string"}
        tuple_fields = (("CODIGO_DA_TAXA", 22, 26), ("TAXA_TEORICA", 53, 66))  # 1-based, inclusive
        dict_implied_decimals = {"TAXA_TEORICA": 7}
        dict_signs = {"TAXA_TEORICA": "SINAL"}                   # with ("SINAL", 52, 52)

The whole member is decoded in memory — fine for the few-megabyte files of this family;
stream line by line if a sibling ever ships hundreds of megabytes.

``_REQUIRED_ATTRS``: Attributes a concrete reader must set. The parent's creation-time guard
would reject this intermediate base itself, so the base holds empty placeholders and the check
moves here.
"""

from __future__ import annotations

import csv
from pathlib import Path
import re

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.text import lf_numbered_lines
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import read_wrapped_text_member
from opendata_b3.search_trading_session._base_pregao_reader import _BasePregaoReader


_REQUIRED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "cls_contract",
    "dict_dtypes",
    "tuple_fields",
)


_RE_ASCII_DIGITS: re.Pattern[str] = re.compile(r"[0-9]+")


@type_checker
def _insert_decimal_point(str_digits: str, *, int_places: int) -> str:
    """Return ``str_digits`` with ``int_places`` implied decimals made explicit, as text.

    Done on the text so no digit is lost to a context precision.

    Parameters
    ----------
    str_digits : str
        ASCII digits only.
    int_places : int
        Number of implied decimal places.

    Returns
    -------
    str
        E.g. ``("0000716", 7)`` -> ``"0.0000716"``; the integer part has no leading zeros.
    """
    if int_places == 0:
        return str_digits.lstrip("0") or "0"
    str_padded = str_digits.rjust(int_places + 1, "0")
    return (str_padded[:-int_places].lstrip("0") or "0") + "." + str_padded[-int_places:]


@type_checker
def _require_layout_attributes(cls_reader: type[_BasePregaoFixedWidthReader]) -> None:
    """Refuse a reader that leaves a required attribute empty.

    Parameters
    ----------
    cls_reader : type
        The subclass.

    Raises
    ------
    NotImplementedError
        Naming the first one.
    """
    list_empty = [str_attr for str_attr in _REQUIRED_ATTRS if not getattr(cls_reader, str_attr)]
    if list_empty:
        raise NotImplementedError(
            f"{cls_reader.__name__} must set class attribute: {list_empty[0]}"
        )


@type_checker
def _require_sign_places(cls_reader: type[_BasePregaoFixedWidthReader]) -> None:
    """Refuse a signed column without implied decimals.

    Parameters
    ----------
    cls_reader : type
        The subclass.

    Raises
    ------
    ValueError
        If there is one.
    """
    if set(cls_reader.dict_signs) - set(cls_reader.dict_implied_decimals):
        raise ValueError(
            f"{cls_reader.__name__}: dict_signs needs dict_implied_decimals for the column"
        )


@type_checker
def _require_declared_fields(cls_reader: type[_BasePregaoFixedWidthReader]) -> None:
    """Refuse a reference to a field the layout does not declare.

    Parameters
    ----------
    cls_reader : type
        The subclass.

    Raises
    ------
    ValueError
        Naming them.
    """
    set_names = {str_name for str_name, _, _ in cls_reader.tuple_fields}
    set_used = (
        set(cls_reader.dict_implied_decimals)
        | set(cls_reader.dict_signs)
        | set(cls_reader.dict_signs.values())
        | {v for v in cls_reader.dict_implied_decimals.values() if isinstance(v, str)}
    )
    if set_used - set_names:
        raise ValueError(
            f"{cls_reader.__name__}: undeclared field(s) {sorted(set_used - set_names)}"
        )


@type_checker
def _require_places(str_places: str, *, int_row: int) -> None:
    """Refuse a number of decimal places that is not digits.

    Parameters
    ----------
    str_places : str
        The text.
    int_row : int
        Line number.

    Raises
    ------
    ValueError
        If it is not ASCII digits.
    """
    if not _RE_ASCII_DIGITS.fullmatch(str_places):
        raise ValueError(f"line {int_row}: bad decimal places {str_places!r}")


@type_checker
def _require_digits(str_digits: str, *, str_name: str, int_row: int) -> None:
    """Refuse an amount that is not digits.

    Parameters
    ----------
    str_digits : str
        The text.
    str_name : str
        The column.
    int_row : int
        Line number.

    Raises
    ------
    ValueError
        If it is not ASCII digits.
    """
    if not _RE_ASCII_DIGITS.fullmatch(str_digits):
        raise ValueError(f"line {int_row}: {str_name} is not numeric: {str_digits!r}")


class _BasePregaoFixedWidthReader(_BasePregaoReader):
    """Template-method base for a fixed-width text file inside a ``.ex_`` archive.

    Attributes
    ----------
    tuple_fields : tuple of (str, int, int)
        ``(column, start, end)`` per field, **1-based and inclusive** — exactly the *Início* and
        *Fim* columns of B3's layout document. Output columns follow this order.
    dict_implied_decimals : dict of {str: int | str}
        Numeric columns whose decimal point is implied: ``{"RATE": 7}`` turns ``"0000716"`` into
        ``"0.0000716"`` (seven places), so the exact text reaches ``Decimal``. A ``str`` value
        names a declared column that holds the number of places on each record (kept in the
        output), for layouts with a per-record "decimal places" field.
    dict_signs : dict of {str: str}
        ``{value column: sign column}``. The sign field (``+`` or ``-``) is folded into the value
        and the sign column is **not** emitted.
    dict_fields_by_width : dict of {int: tuple}
        Optional per-line-width layouts, for a file whose records come in more than one width
        (a field that widens by a fixed amount). A line whose length is a key is sliced with that
        layout; every other line uses :attr:`tuple_fields`. Column names must be the same set in
        every layout.
    tuple_zero_as_null : tuple of str
        Columns whose all-zero cell (a sentinel such as the date ``00000000``) becomes null.
    str_encoding : str
        Text encoding of the member (default ``"latin-1"``: the files carry accented Portuguese,
        e.g. ``IPCA SINTÉTICO``, and no UTF-8 BOM).
    """

    str_source_key = ""
    cls_contract: FileContract = None  # type: ignore[assignment]  # placeholder
    dict_dtypes = {}  # noqa: RUF012
    tuple_fields: tuple[tuple[str, int, int], ...] = ()
    dict_implied_decimals: dict[str, int | str] = {}  # noqa: RUF012 — read-only class config
    dict_signs: dict[str, str] = {}  # noqa: RUF012 — read-only class config
    dict_fields_by_width: dict[int, tuple[tuple[str, int, int], ...]] = {}  # noqa: RUF012
    tuple_zero_as_null: tuple[str, ...] = ()
    str_encoding: str = "latin-1"
    str_csv_sep: str = ";"

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Fail at class creation if :attr:`tuple_fields` is missing or inconsistent.

        Parameters
        ----------
        **kwargs : object
            Forwarded to the parent.

        Raises
        ------
        NotImplementedError
            If a required class attribute is absent.
        ValueError
            If a sign column or implied-decimal column is not declared in ``tuple_fields``.
        """
        super().__init_subclass__(**kwargs)
        _require_layout_attributes(cls)
        _require_sign_places(cls)
        _require_declared_fields(cls)

    def locate_table(self, path_download: Path) -> Path:
        """Unwrap the ``.ex_`` and write its fixed-width rows as a CSV beside the download.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded ZIP holding the self-extracting member.

        Returns
        -------
        pathlib.Path
            A UTF-8 CSV (header + one line per record) ready for ``read_table``.

        Raises
        ------
        ValueError
            If the archive layout is not the one described above, a line is not exactly the
            declared width, or a sign/numeric field is malformed.
        """
        _, str_text = read_wrapped_text_member(path_download, str_encoding=self.str_encoding)
        set_sign_cols = set(self.dict_signs.values())
        list_out_cols = [
            str_name for str_name, _, _ in self.tuple_fields if str_name not in set_sign_cols
        ]
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(list_out_cols)
            writer.writerows(
                self._parse_line(str_line, int_row=int_row, list_out_cols=list_out_cols)
                for int_row, str_line in lf_numbered_lines(str_text)
            )
        return path_csv

    def _parse_line(self, str_line: str, *, int_row: int, list_out_cols: list[str]) -> list[str]:
        """Slice one record by position and fold implied decimals and signs.

        Parameters
        ----------
        str_line : str
            One record of the text member.
        int_row : int
            1-based line number, for error messages.
        list_out_cols : list of str
            The columns to emit, in order.

        Returns
        -------
        list of str
            The stripped cell texts, in ``list_out_cols`` order.

        Raises
        ------
        ValueError
            If the line is not exactly the layout width, or a numeric/sign field is malformed.
        """
        dict_cells = self._slice_line(str_line, int_row=int_row)
        dict_cells.update(
            {
                str_name: ""
                for str_name in self.tuple_zero_as_null
                if dict_cells[str_name] and not dict_cells[str_name].strip("0")
            }
        )
        for str_name, places in self.dict_implied_decimals.items():
            self._scale_cell(dict_cells, str_name=str_name, places=places, int_row=int_row)
        return [dict_cells[str_name] for str_name in list_out_cols]

    def _slice_line(self, str_line: str, *, int_row: int) -> dict[str, str]:
        """Cut a fixed-width line into its named cells.

        Parameters
        ----------
        str_line : str
            The line.
        int_row : int
            Its number.

        Returns
        -------
        dict of {str: str}
            Field to stripped text.

        Raises
        ------
        ValueError
            If the line has another width than its layout.
        """
        tuple_fields = self.dict_fields_by_width.get(len(str_line), self.tuple_fields)
        int_width = max(int_end for _, _, int_end in tuple_fields)
        if len(str_line) != int_width:
            raise ValueError(f"line {int_row}: {len(str_line)} chars, layout needs {int_width}")
        return {
            str_name: str_line[int_start - 1 : int_end].strip()
            for str_name, int_start, int_end in tuple_fields
        }

    def _scale_cell(
        self, dict_cells: dict[str, str], *, str_name: str, places: int | str, int_row: int
    ) -> None:
        """Insert the implied decimal point and the sign into one cell.

        Parameters
        ----------
        dict_cells : dict of {str: str}
            The line's cells, updated in place.
        str_name : str
            The column.
        places : int or str
            Number of places, or the column that states it.
        int_row : int
            Line number.
        """
        str_places = dict_cells[places] if isinstance(places, str) else str(places)
        _require_places(str_places, int_row=int_row)
        str_digits = dict_cells[str_name]
        _require_digits(str_digits, str_name=str_name, int_row=int_row)
        str_value = _insert_decimal_point(str_digits, int_places=int(str_places))
        str_sign = self._sign_of(dict_cells, str_name=str_name, int_row=int_row)
        dict_cells[str_name] = ("-" if str_sign == "-" else "") + str_value

    def _sign_of(self, dict_cells: dict[str, str], *, str_name: str, int_row: int) -> str:
        """Return the sign of a column, ``+`` when the layout declares none.

        Parameters
        ----------
        dict_cells : dict of {str: str}
            The line's cells.
        str_name : str
            The column.
        int_row : int
            Line number.

        Returns
        -------
        str
            ``+`` or ``-``.

        Raises
        ------
        ValueError
            For any other sign text.
        """
        str_sign = dict_cells[self.dict_signs[str_name]] if str_name in self.dict_signs else "+"
        if str_sign not in {"+", "-"}:
            raise ValueError(f"line {int_row}: bad sign for {str_name}: {str_sign!r}")
        return str_sign
