"""Unit tests for the BDI consolidated derivatives trades readers.

The lifecycle is covered by ``test_base_bdi_reader``; here the readers' declarations are checked
offline against rows excerpted from live responses (session 2026-12-07): a traded series, a
series with only an adjustment, and an after-hours series.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import (
    BDI_CONSOLIDATED_TRADES_DERIVATIVES,
    BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER,
)
from opendata_b3.daily_bulletin import (
    BdiConsolidatedTradesDerivativesAfterReader,
    BdiConsolidatedTradesDerivativesReader,
)


_DATE = date(2026, 12, 7)
_TS = "2026-12-07T00:00:00"
_COLS = [
    "RptDt", "TckrSymb", "ISIN", "SgmtNm", "Mkt", "OpenPric", "MinPric", "MaxPric",
    "TradAvrgPric", "LastPric", "Osc", "AdjstdQt", "AdjstdQtTax", "PrvsAdjstdQt", "RefPric",
    "VartnPts", "AdjstdValCtrct", "BestBidPric", "BestAskPric", "TradQty", "FinInstrmQty",
    "NtlFinVol",
]  # fmt: skip
_COLS_AFTER = [
    "RptDt", "TckrSymb", "ISIN", "SgmtNm", "Mkt", "OpenPric", "MinPric", "MaxPric",
    "TradAvrgPric", "LastPric", "Osc", "AdjstdQt", "VartnPts", "AdjstdValCtrct", "BestBidPric",
    "BestAskPric", "TradQty", "FinInstrmQty", "NtlFinVol",
]  # fmt: skip
_ROWS = [
    [_TS, "AXIAOF27", "BRAXIA310014", "FINANCIAL", "FUTURE", 48.85, 48.44, 49.77, 49.28, 48.44,
     -0.77, 48.54, None, 48.82, None, -0.28, -0.28, None, None, 32, 15300, 754071],
    [_TS, "ABEVOF27", "BRABEV310043", "FINANCIAL", "FUTURE", None, None, None, None, None,
     None, 16.46, None, 16.47, None, -0.01, -0.01, None, None, None, None, None],
]  # fmt: skip
_ROWS_AFTER = [
    [_TS, "BGIF27", "BRBMEFBGI7Y7", "AGRIBUSINESS", "FUTURE", 404, 404, 404.05, 404.01, 404,
     -0.19, 404.8, 2.9, 650.3479999999998, 403.6, 404, 7, 10, 1333233],
    [_TS, "BGIJ27", "BRBMEFBGI849", "AGRIBUSINESS", "FUTURE", None, None, None, None, None,
     None, 404.05, 3.4, 1122, 402.5, None, None, None, None],
]  # fmt: skip


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve each reader's excerpt as one page and then an empty one.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        bool_after = "DerivativesAfter" in str_url
        list_cols = _COLS_AFTER if bool_after else _COLS
        list_rows = (_ROWS_AFTER if bool_after else _ROWS) if int_page == 1 else []
        dict_table = {"columns": [{"name": str_col} for str_col in list_cols], "values": list_rows}
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_readers_target_their_endpoints_with_the_ticker_sort() -> None:
    """Each URL names its own table and asks for the unique ticker sort."""
    str_regular = BdiConsolidatedTradesDerivativesReader(_DATE).build_url(1)
    str_after = BdiConsolidatedTradesDerivativesAfterReader(_DATE).build_url(1)

    assert "/ConsolidatedTradesDerivatives/2026-12-07/2026-12-07/1/" in str_regular
    assert "/ConsolidatedTradesDerivativesAfter/2026-12-07/2026-12-07/1/" in str_after
    assert str_regular.endswith("?sort=TckrSymb")
    assert str_after.endswith("?sort=TckrSymb")


def test_only_the_regular_table_is_declared_paginated() -> None:
    """The regular table spans eight pages; the after-hours one fits on one."""
    assert BdiConsolidatedTradesDerivativesReader.int_max_pages is None
    assert BdiConsolidatedTradesDerivativesAfterReader.int_max_pages == 1


def test_contracts_pin_the_source_columns() -> None:
    """22 regular and 19 after-hours columns; the latter lacks the three file-only ones."""
    tuple_regular = BDI_CONSOLIDATED_TRADES_DERIVATIVES.tuple_required
    tuple_after = BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER.tuple_required

    assert len(tuple_regular) == 22
    assert len(tuple_after) == 19
    assert set(tuple_regular) - set(tuple_after) == {"ADJSTD_QT_TAX", "PRVS_ADJSTD_QT", "REF_PRIC"}


@pytest.mark.usefixtures("_patch_download")
def test_read_regular_types_every_column() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()

    assert len(df_out) == 2
    assert df_out["RPT_DT"].iloc[0] == _DATE
    assert str(df_out["TRAD_QTY"].dtype) == "Int64"
    assert df_out["TRAD_QTY"].isna().sum() == 1
    ser_traded = df_out.iloc[0]
    assert ser_traded["OPEN_PRIC"] == Decimal("48.85")
    assert ser_traded["OSC"] == Decimal("-0.77")
    assert ser_traded["NTL_FIN_VOL"] == Decimal("754071")
    assert ser_traded["MKT"] == "FUTURE"


@pytest.mark.usefixtures("_patch_download")
def test_read_after_hours_keeps_source_float_noise_exactly() -> None:
    """``AdjstdValCtrct`` keeps the digits B3 sent, with no binary-float rounding."""
    df_out = BdiConsolidatedTradesDerivativesAfterReader(_DATE).read()

    assert len(df_out) == 2
    assert df_out["ADJSTD_VAL_CTRCT"].iloc[0] == Decimal("650.3479999999998")
    assert df_out["BEST_BID_PRIC"].iloc[0] == Decimal("403.6")
    assert "REF_PRIC" not in df_out.columns


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    for cls_reader in (
        BdiConsolidatedTradesDerivativesReader,
        BdiConsolidatedTradesDerivativesAfterReader,
    ):
        set_declared = (
            set(cls_reader.dict_dtypes)
            | set(cls_reader.list_date_cols)
            | set(cls_reader.list_decimal_cols)
        )

        assert set(cls_reader.cls_contract.tuple_required) == set_declared
