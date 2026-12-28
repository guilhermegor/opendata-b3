"""Unit tests for the BDI after-market equities trades reader.

The lifecycle is covered by ``test_base_bdi_reader``; here the declarations are checked offline
against rows excerpted from the live response of 2026-12-23: an odd-lot ticker whose average
price has many digits, and a BDR.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from served_downloads import serve_bdi

from opendata_b3.daily_bulletin import BdiEquitiesConsolidatedTradesAfterMktReader


_DATE = date(2026, 12, 23)
_COLS = [
    "RptDt", "TckrSymb", "ISIN", "SgmtNm", "Mkt", "TradAvrgPric", "FinInstrmQty", "NtlFinVol",
]  # fmt: skip
_ROWS = """[
["2026-12-23T00:00:00", "ABCB4F", "BRABCBACNPR4", "ODD LOT", "EQUITY-CASH",
 23.68285714285714, 28, 663.12],
["2026-12-23T00:00:00", "AAPL34", "BRAAPLBDR004", "CASH", "EQUITY-CASH", 96.52, 2, 193.04]
]"""
_AVERAGE = Decimal("23.68285714285714")
_VOLUME = Decimal("663.12")
_QUANTITY = 28
_ROW_COUNT = 2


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
    str_url = BdiEquitiesConsolidatedTradesAfterMktReader(_DATE).build_url(1)
    assert str_url.endswith(
        "/ConsolidatedTradesRVAfter/2026-12-23/2026-12-23/1/1000?sort=TckrSymb"
    )


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_fixture_row() -> None:
    """The read stops at the empty page with both rows."""
    df_out = BdiEquitiesConsolidatedTradesAfterMktReader(_DATE).read()
    assert len(df_out) == _ROW_COUNT


@pytest.mark.usefixtures("_patch_download")
def test_read_parses_the_report_date() -> None:
    """The report date parses to the session date."""
    df_out = BdiEquitiesConsolidatedTradesAfterMktReader(_DATE).read()
    assert df_out["RPT_DT"].iloc[0] == _DATE


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_every_digit_of_the_average_price() -> None:
    """``TRAD_AVRG_PRIC`` equals the source digits."""
    df_out = BdiEquitiesConsolidatedTradesAfterMktReader(_DATE).read()
    assert df_out["TRAD_AVRG_PRIC"].iloc[0] == _AVERAGE


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_financial_volume_exact() -> None:
    """``NTL_FIN_VOL`` equals the source digits."""
    df_out = BdiEquitiesConsolidatedTradesAfterMktReader(_DATE).read()
    assert df_out["NTL_FIN_VOL"].iloc[0] == _VOLUME


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_quantity() -> None:
    """``FIN_INSTRM_QTY`` of the first row is the source's."""
    df_out = BdiEquitiesConsolidatedTradesAfterMktReader(_DATE).read()
    assert df_out["FIN_INSTRM_QTY"].iloc[0] == _QUANTITY


def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    cls_reader = BdiEquitiesConsolidatedTradesAfterMktReader
    set_declared = (
        set(cls_reader.dict_dtypes)
        | set(cls_reader.list_date_cols)
        | set(cls_reader.list_decimal_cols)
    )
    assert set(cls_reader.cls_contract.tuple_required) == set_declared
