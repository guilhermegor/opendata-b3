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


def test_regular_reader_targets_its_endpoint() -> None:
    """Each URL names its own table and asks for the unique ticker sort."""
    str_regular = BdiConsolidatedTradesDerivativesReader(_DATE).build_url(1)
    assert "/ConsolidatedTradesDerivatives/2026-12-07/2026-12-07/1/" in str_regular


def test_after_hours_reader_targets_its_endpoint() -> None:
    """Each URL names its own table and asks for the unique ticker sort."""
    str_after = BdiConsolidatedTradesDerivativesAfterReader(_DATE).build_url(1)
    assert "/ConsolidatedTradesDerivativesAfter/2026-12-07/2026-12-07/1/" in str_after


def test_regular_reader_sorts_by_ticker() -> None:
    """Each URL names its own table and asks for the unique ticker sort."""
    str_regular = BdiConsolidatedTradesDerivativesReader(_DATE).build_url(1)
    assert str_regular.endswith("?sort=TckrSymb")


def test_after_hours_reader_sorts_by_ticker() -> None:
    """Each URL names its own table and asks for the unique ticker sort."""
    str_after = BdiConsolidatedTradesDerivativesAfterReader(_DATE).build_url(1)
    assert str_after.endswith("?sort=TckrSymb")


def test_reader_is_declared_paginated() -> None:
    """The regular table spans eight pages; the after-hours one fits on one."""
    assert BdiConsolidatedTradesDerivativesReader.int_max_pages is None


def test_reader_is_declared_single_page() -> None:
    """The regular table spans eight pages; the after-hours one fits on one."""
    assert BdiConsolidatedTradesDerivativesAfterReader.int_max_pages == 1


def test_regular_contract_pins_22_columns() -> None:
    """22 regular and 19 after-hours columns; the latter lacks the three file-only ones."""
    tuple_regular = BDI_CONSOLIDATED_TRADES_DERIVATIVES.tuple_required
    assert len(tuple_regular) == 22


def test_after_hours_contract_pins_19_columns() -> None:
    """22 regular and 19 after-hours columns; the latter lacks the three file-only ones."""
    tuple_after = BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER.tuple_required
    assert len(tuple_after) == 19


def test_after_hours_contract_lacks_only_the_adjustment_columns() -> None:
    """22 regular and 19 after-hours columns; the latter lacks the three file-only ones."""
    tuple_regular = BDI_CONSOLIDATED_TRADES_DERIVATIVES.tuple_required
    tuple_after = BDI_CONSOLIDATED_TRADES_DERIVATIVES_AFTER.tuple_required
    assert set(tuple_regular) - set(tuple_after) == {"ADJSTD_QT_TAX", "PRVS_ADJSTD_QT", "REF_PRIC"}


@pytest.mark.usefixtures("_patch_download")
def test_read_regular_returns_every_fixture_row() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    assert len(df_out) == 2


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_rpt_dt_value_of_row_0() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    assert df_out["RPT_DT"].iloc[0] == _DATE


@pytest.mark.usefixtures("_patch_download")
def test_read_types_trad_qty_as_int64() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    assert str(df_out["TRAD_QTY"].dtype) == "Int64"


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_one_missing_trade_quantity() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    assert df_out["TRAD_QTY"].isna().sum() == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_open_price_exact() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    ser_traded = df_out.iloc[0]
    assert ser_traded["OPEN_PRIC"] == Decimal("48.85")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_oscillation_exact() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    ser_traded = df_out.iloc[0]
    assert ser_traded["OSC"] == Decimal("-0.77")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_financial_volume_exact() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    ser_traded = df_out.iloc[0]
    assert ser_traded["NTL_FIN_VOL"] == Decimal("754071")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_market() -> None:
    """Decimals stay exact, counts are Int64 (null without a trade), dates are dates."""
    df_out = BdiConsolidatedTradesDerivativesReader(_DATE).read()
    ser_traded = df_out.iloc[0]
    assert ser_traded["MKT"] == "FUTURE"


@pytest.mark.usefixtures("_patch_download")
def test_read_after_hours_returns_every_fixture_row() -> None:
    """``AdjstdValCtrct`` keeps the digits B3 sent, with no binary-float rounding."""
    df_out = BdiConsolidatedTradesDerivativesAfterReader(_DATE).read()
    assert len(df_out) == 2


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_adjstd_val_ctrct_value_of_row_0() -> None:
    """``AdjstdValCtrct`` keeps the digits B3 sent, with no binary-float rounding."""
    df_out = BdiConsolidatedTradesDerivativesAfterReader(_DATE).read()
    assert df_out["ADJSTD_VAL_CTRCT"].iloc[0] == Decimal("650.3479999999998")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_best_bid_pric_value_of_row_0() -> None:
    """``AdjstdValCtrct`` keeps the digits B3 sent, with no binary-float rounding."""
    df_out = BdiConsolidatedTradesDerivativesAfterReader(_DATE).read()
    assert df_out["BEST_BID_PRIC"].iloc[0] == Decimal("403.6")


@pytest.mark.usefixtures("_patch_download")
def test_after_hours_read_has_no_reference_price() -> None:
    """``AdjstdValCtrct`` keeps the digits B3 sent, with no binary-float rounding."""
    df_out = BdiConsolidatedTradesDerivativesAfterReader(_DATE).read()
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
