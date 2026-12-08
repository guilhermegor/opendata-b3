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
        dict_dtypes = {"RATE_CODE": "string"}
        tuple_fields = (("RATE_CODE", 22, 26), ("RATE", 53, 66))   # 1-based, inclusive
        dict_implied_decimals = {"RATE": 7}
        dict_signs = {"RATE": "RATE_SIGN"}                       # with ("RATE_SIGN", 52, 52)

The whole member is decoded in memory — fine for the few-megabyte files of this family;
stream line by line if a sibling ever ships hundreds of megabytes.
"""

from __future__ import annotations

import csv
from decimal import Decimal
import io
from pathlib import Path
import zipfile

from opendata_b3._internal.utils.tabular_reader import FileContract
from opendata_b3._internal.utils.zip_extractor import extract_member_to_memory
from opendata_b3.search_trading_session._base_pregao_reader import _BasePregaoReader


# Attributes a concrete reader must set. The parent's creation-time guard would reject this
# intermediate base itself, so the base holds empty placeholders and the check moves here.
_REQUIRED_ATTRS: tuple[str, ...] = (
    "str_source_key",
    "cls_contract",
    "dict_dtypes",
    "tuple_fields",
)


class _BasePregaoFixedWidthReader(_BasePregaoReader):
    """Template-method base for a fixed-width text file inside a ``.ex_`` archive.

    Attributes
    ----------
    tuple_fields : tuple of (str, int, int)
        ``(column, start, end)`` per field, **1-based and inclusive** — exactly the *Início* and
        *Fim* columns of B3's layout document. Output columns follow this order.
    dict_implied_decimals : dict of {str: int}
        Numeric columns whose decimal point is implied: ``{"RATE": 7}`` turns ``"0000716"`` into
        ``"0.0000716"`` (seven places), so the exact text reaches ``Decimal``.
    dict_signs : dict of {str: str}
        ``{value column: sign column}``. The sign field (``+`` or ``-``) is folded into the value
        and the sign column is **not** emitted.
    str_encoding : str
        Text encoding of the member (default ``"latin-1"``: the files carry accented Portuguese,
        e.g. ``IPCA SINTÉTICO``, and no UTF-8 BOM).
    """

    str_source_key = ""
    cls_contract: FileContract = None  # type: ignore[assignment]  # placeholder
    dict_dtypes = {}  # noqa: RUF012
    tuple_fields: tuple[tuple[str, int, int], ...] = ()
    dict_implied_decimals: dict[str, int] = {}  # noqa: RUF012 — read-only class config
    dict_signs: dict[str, str] = {}  # noqa: RUF012 — read-only class config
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
        for str_attr in _REQUIRED_ATTRS:
            if not getattr(cls, str_attr):
                raise NotImplementedError(f"{cls.__name__} must set class attribute: {str_attr}")
        set_names = {str_name for str_name, _, _ in cls.tuple_fields}
        set_used = (
            set(cls.dict_implied_decimals) | set(cls.dict_signs) | set(cls.dict_signs.values())
        )
        if set_used - set_names:
            raise ValueError(f"{cls.__name__}: undeclared field(s) {sorted(set_used - set_names)}")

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
            If the archive layout is not the one described above, a line is shorter than the
            declared layout, or a sign/numeric field is malformed.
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
            str_text = zip_inner.read(list_inner[0]).decode(self.str_encoding)

        set_sign_cols = set(self.dict_signs.values())
        list_out_cols = [
            str_name for str_name, _, _ in self.tuple_fields if str_name not in set_sign_cols
        ]
        path_csv = path_download.with_name(path_download.name + ".csv")
        with path_csv.open("w", encoding="utf-8", newline="") as file_csv:
            writer = csv.writer(file_csv, delimiter=self.str_csv_sep)
            writer.writerow(list_out_cols)
            for int_row, str_line in enumerate(str_text.splitlines(), start=1):
                if not str_line.strip():
                    continue
                writer.writerow(self._parse_line(str_line, int_row, list_out_cols))
        return path_csv

    def _parse_line(self, str_line: str, int_row: int, list_out_cols: list[str]) -> list[str]:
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
            If the line is shorter than the layout, or a numeric/sign field is malformed.
        """
        int_width = max(int_end for _, _, int_end in self.tuple_fields)
        if len(str_line) < int_width:
            raise ValueError(f"line {int_row}: {len(str_line)} chars, layout needs {int_width}")
        dict_cells = {
            str_name: str_line[int_start - 1 : int_end].strip()
            for str_name, int_start, int_end in self.tuple_fields
        }
        for str_name, int_places in self.dict_implied_decimals.items():
            str_digits = dict_cells[str_name]
            if not str_digits.isdigit():
                raise ValueError(f"line {int_row}: {str_name} is not numeric: {str_digits!r}")
            str_value = format(Decimal(str_digits).scaleb(-int_places), "f")
            str_sign = (
                dict_cells[self.dict_signs[str_name]] if str_name in self.dict_signs else "+"
            )
            if str_sign not in ("+", "-"):
                raise ValueError(f"line {int_row}: bad sign for {str_name}: {str_sign!r}")
            dict_cells[str_name] = ("-" if str_sign == "-" else "") + str_value
        return [dict_cells[str_name] for str_name in list_out_cols]
