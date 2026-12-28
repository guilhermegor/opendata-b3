"""Unit tests for the BDI consolidated equities trades reader.

The lifecycle is covered by ``test_base_bdi_reader``; here the declarations are checked offline
against rows excerpted from the live response of 2026-12-23: a traded BDR, an option exercise
and an option series with only a reference price.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from served_downloads import serve_bdi

from opendata_b3.daily_bulletin import BdiEquitiesConsolidatedTradesReader


_DATE = date(2026, 12, 23)
_COLS = [
    "RptDt", "TckrSymb", "ISIN", "SgmtNm", "Mkt", "OpenPric", "MinPric", "MaxPric",
    "TradAvrgPric", "LastPric", "Osc", "AdjstdQt", "AdjstdQtTax", "PrvsAdjstdQt", "RefPric",
    "VartnPts", "AdjstdValCtrct", "BestBidPric", "BestAskPric", "TradQty", "FinInstrmQty",
    "NtlFinVol",
]  # fmt: skip
_ROWS = """[
["2026-12-23T00:00:00", "AAPL34", "BRAAPLBDR004", "CASH", "EQUITY-CASH", 96.42, 96.34, 97.12,
 96.67, 96.52, -0.58, null, null, null, null, null, null, 96.35, 96.95, 1415, 555327,
 53684666.44],
["2026-12-23T00:00:00", "ABEVL131W4E", "BRABEV3L0Q65", "EQUITY-CASH", "12", 12.81, 12.81,
 12.81, 12.81, 12.81, 0, null, null, null, null, null, null, null, null, 1, 22800, 292068],
["2026-12-23T00:00:00", "NVDCA131", "BRNVDC9A02O9", "EQUITY CALL", "EQUITY-DERIVATE", null,
 null, null, null, null, null, null, null, null, 0.01, null, null, null, null, null, null,
 null]
]"""
_ROW_COUNT = 3
_UNTRADED_COUNT = 1
_EXERCISE_MARKET = "12"
_EXERCISE_QUANTITY = 22800
_VOLUME = Decimal("53684666.44")
_OSCILLATION = Decimal("-0.58")
_REFERENCE = Decimal("0.01")


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as one page and then an empty one.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    serve_bdi(monkeypatch, list_columns=_COLS, dict_pages={1: _ROWS})


def test_reader_targets_its_endpoint_sorted_by_ticker() -> None:
    """The URL names the table and asks for the unique ticker sort."""
    str_url = BdiEquitiesConsolidatedTradesReader(_DATE).build_url(1)
    assert str_url.endswith(
        "/ConsolidatedTradesEquities/2026-12-23/2026-12-23/1/1000?sort=TckrSymb"
    )


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_fixture_row() -> None:
    """The read stops at the empty page with the three rows."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert len(df_out) == _ROW_COUNT


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_exercise_market_as_text() -> None:
    """The option exercise keeps B3's market code."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert df_out["MKT"].iloc[1] == _EXERCISE_MARKET


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_exercise_quantity() -> None:
    """``FIN_INSTRM_QTY`` of the exercise is the source's."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert df_out["FIN_INSTRM_QTY"].iloc[1] == _EXERCISE_QUANTITY


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_untraded_quantity_null() -> None:
    """Only the series without a trade has no ``TRAD_QTY``."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert df_out["TRAD_QTY"].isna().sum() == _UNTRADED_COUNT


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_reference_price_of_an_untraded_series() -> None:
    """``REF_PRIC`` equals the source digits."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert df_out["REF_PRIC"].iloc[2] == _REFERENCE


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_oscillation_exact() -> None:
    """The oscillation equals the source digits, sign included."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert df_out["OSC"].iloc[0] == _OSCILLATION


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_financial_volume_exact() -> None:
    """``NTL_FIN_VOL`` equals the source digits."""
    df_out = BdiEquitiesConsolidatedTradesReader(_DATE).read()
    assert df_out["NTL_FIN_VOL"].iloc[0] == _VOLUME


def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    cls_reader = BdiEquitiesConsolidatedTradesReader
    set_declared = (
        set(cls_reader.dict_dtypes)
        | set(cls_reader.list_date_cols)
        | set(cls_reader.list_decimal_cols)
    )
    assert set(cls_reader.cls_contract.tuple_required) == set_declared
