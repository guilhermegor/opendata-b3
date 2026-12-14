"""B3 tradable security list (``SecurityList{yymmdd}.zip``).

The download is a ZIP holding a ZIP with two members, a CSV and a JSON of the same list. Only the
CSV is read (the JSON is 2.7x larger, with nested groups). The layout is B3's "Security Definition
Report v1.0.1" PDF plus the UMDF specifications (which add ``OptPayoutType``); the contract is the
CSV's own 71-column FIX-tag header, captured 2026-12-08 against
``SecurityList_261207-050002.csv``. Columns keep the header's names.

Every column not typed otherwise is ``string``; ``IndexPct``, ``IndexTheoreticalQty``, ``ApplID``
and ``LegRatioQty`` carry several values joined by ``/`` in one cell. The whole CSV (about 48 MB)
is read in memory.
"""

from __future__ import annotations

from pathlib import Path

from opendata_b3._internal.config.contracts.search_trading_session.tradable_security_list import (
    TRADABLE_SECURITY_LIST,
)
from opendata_b3._internal.utils.zip_extractor import extract_all
from opendata_b3.search_trading_session._base_pregao_reader import (
    PREGAO_DOWNLOAD_BASE,
    _BasePregaoReader,
)


_COUNT_COLUMNS: tuple[str, ...] = (
    "NoApplIDs",
    "NoInstrAttrib",
    "NoUnderlyings",
    "NoLegs",
    "NoTickRules",
    "NoLotTypeRules",
)


_DATE_COLUMNS: tuple[str, ...] = (
    "MaturityDate",
    "IssueDate",
    "SettlDate",
    "DatedDate",
    "StartDate",
    "EndDate",
)
_DECIMAL_COLUMNS: tuple[str, ...] = (
    "StrikePrice",
    "ContractMultiplier",
    "MinPriceIncrement",
    "PriceDivisor",
)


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
        "MinOrderQty": "Int64",
        "MaxOrderQty": "Int64",
        "MinLotSize": "Int64",
        "MinCrossQty": "Int64",
        "NoSharesIssued": "Int64",
        "TickSizeDenominator": "Int64",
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

    def locate_table(self, path_download: Path) -> Path:
        """Extract the nested archive and return its CSV member (the JSON is ignored).

        Parameters
        ----------
        path_download : pathlib.Path
            The downloaded outer archive.

        Returns
        -------
        pathlib.Path
            The extracted ``.csv``.

        Raises
        ------
        ValueError
            If the nested archive does not hold exactly one CSV.
        """
        path_dir = path_download.parent / f"{path_download.name}_extracted"
        list_paths = extract_all(path_download, path_dir)
        for path_inner in [p for p in list_paths if p.suffix.lower() == ".zip"]:
            list_paths += extract_all(path_inner, path_dir / path_inner.stem)
        list_csv = [p for p in list_paths if p.suffix.lower() == ".csv"]
        if len(list_csv) != 1:
            raise ValueError(f"expected one CSV in {path_download.name}, got {len(list_csv)}")
        return list_csv[0]
