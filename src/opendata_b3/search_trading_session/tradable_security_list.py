"""B3 tradable security list (``SecurityList{yymmdd}.zip``).

The download is a ZIP holding a ZIP with two members, a CSV and a JSON of the same list. Only the
CSV is read (the JSON is 2.7x larger, with nested groups). The layout is B3's "Security Definition
Report v1.0.1" PDF plus the UMDF specifications (which add ``OptPayoutType``); the contract is the
CSV's own 71-column FIX-tag header, captured 2026-12-08 against
``SecurityList_261207-050002.csv``. Each column is its FIX tag in ``UPPER_SNAKE``
(``SecurityIDSource`` -> ``SECURITY_IDSOURCE``).

Every column not typed otherwise is ``string``; ``INDEX_PCT``, ``INDEX_THEORETICAL_QTY``,
``APPL_ID`` and ``LEG_RATIO_QTY`` carry several values joined by ``/`` in one cell. The whole CSV
(about 48 MB) is read in memory.
"""

from __future__ import annotations

import csv
from pathlib import Path
import shutil

from opendata_b3._internal.config.contracts.search_trading_session.tradable_security_list import (
    TRADABLE_SECURITY_LIST,
)
from opendata_b3._internal.utils.text import pascal_to_upper_snake
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3._internal.utils.zip_extractor import extract_all_nested
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_COUNT_COLUMNS: tuple[str, ...] = (
    "NO_APPL_IDS",
    "NO_INSTR_ATTRIB",
    "NO_UNDERLYINGS",
    "NO_LEGS",
    "NO_TICK_RULES",
    "NO_LOT_TYPE_RULES",
)


_DATE_COLUMNS: tuple[str, ...] = (
    "MATURITY_DATE",
    "ISSUE_DATE",
    "SETTL_DATE",
    "DATED_DATE",
    "START_DATE",
    "END_DATE",
)
_DECIMAL_COLUMNS: tuple[str, ...] = (
    "STRIKE_PRICE",
    "CONTRACT_MULTIPLIER",
    "MIN_PRICE_INCREMENT",
    "PRICE_DIVISOR",
)


@type_checker
def _only_csv(list_paths: list[Path], *, str_source: str) -> Path:
    """Return the one CSV among the extracted files.

    Parameters
    ----------
    list_paths : list of pathlib.Path
        Extracted files.
    str_source : str
        The download's name, for the message.

    Returns
    -------
    pathlib.Path
        The CSV.

    Raises
    ------
    ValueError
        If there is not exactly one.
    """
    list_csv = [p for p in list_paths if p.suffix.lower() == ".csv"]
    if len(list_csv) != 1:
        raise ValueError(f"expected one CSV in {str_source}, got {len(list_csv)}")
    return list_csv[0]


class TradableSecurityListReader(_BasePregaoReader):
    """Reader for the tradable security list of a trading session."""

    str_source_key = "tradable_security_list"
    cls_contract = TRADABLE_SECURITY_LIST
    str_csv_sep = ","
    dict_dtypes = {
        **dict.fromkeys(
            (
                str_col
                for str_col in TRADABLE_SECURITY_LIST.tuple_required
                if str_col not in {*_DATE_COLUMNS, *_DECIMAL_COLUMNS}
            ),
            "string",
        ),
        **dict.fromkeys(_COUNT_COLUMNS, "Int64"),
        "MIN_ORDER_QTY": "Int64",
        "MAX_ORDER_QTY": "Int64",
        "MIN_LOT_SIZE": "Int64",
        "MIN_CROSS_QTY": "Int64",
        "NO_SHARES_ISSUED": "Int64",
        "TICK_SIZE_DENOMINATOR": "Int64",
    }
    list_date_cols = _DATE_COLUMNS
    list_decimal_cols = _DECIMAL_COLUMNS

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=SecurityList{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=SecurityList{self.date_ref:%y%m%d}.zip"

    @staticmethod
    def locate_table(path_download: Path) -> Path:
        """Extract the nested archive and return its CSV, header in ``UPPER_SNAKE``.

        The JSON member is ignored.

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded outer archive.

        Returns
        -------
        pathlib.Path
            A copy of the extracted ``.csv`` with the FIX tags of its header converted.

        Raises
        ------
        ValueError
            If the nested archive does not hold exactly one CSV.
        """
        path_dir = path_download.parent / f"{path_download.name}_extracted"
        list_paths = extract_all_nested(path_download, path_dest_dir=path_dir)
        path_csv = _only_csv(list_paths, str_source=path_download.name)
        path_out = path_csv.with_name(f"{path_csv.stem}_renamed.csv")
        with path_csv.open("rb") as file_in, path_out.open("wb") as file_out:
            list_tags = next(csv.reader([file_in.readline().decode("utf-8-sig")]))
            str_header = ",".join(map(pascal_to_upper_snake, list_tags))
            file_out.write(f"{str_header}\n".encode())
            shutil.copyfileobj(file_in, file_out)
        return path_out
