"""Unit tests for ``BdiConsolidatedTradesAfterMktReader``.

The token flow and CSV envelope are covered by ``test_consolidated_trades.py`` (shared base);
here only what is specific to the after-hours file is checked, offline.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3.daily_bulletin import BdiConsolidatedTradesAfterMktReader


_HEADER = (
    "RptDt;TckrSymb;ISIN;SgmtNm;MinPric;MaxPric;TradAvrgPric;LastPric;OscnPctg;AdjstdQt;"
    "AdjstdQtTax;RefPric;TradQty;FinInstrmQty;NtlFinVol"
)
_ROWS = (
    "2026-12-11;BGIF27;BRBMEFBGI7Y7;AGRIBUSINESS;399,45;400,15;399,7;399,65;-0,05;399,85;;;5;6;"
    "791422,5\n"
    "2026-12-11;BGIJ27;BRBMEFBGI849;AGRIBUSINESS;;;;;;401,25;;;;;\n"
)
_REQUEST_JSON = '{"redirectUrl":"~/download?token=tok","token":"tok"}'


@pytest.fixture
def list_urls(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Patch the download seam; return the URLs requested, in order."""
    str_table = f"Status do Arquivo: Final\n{_HEADER}\n{_ROWS}"
    return serve(
        monkeypatch,
        fn_body=lambda str_url: (_REQUEST_JSON if "requestname" in str_url else str_table).encode(
            "utf-8"
        ),
    )


def test_read_requests_the_after_hours_file(list_urls: list[str]) -> None:
    """The request names the after-hours file, not the regular-session one."""
    BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()

    assert list_urls[0] == (
        "https://arquivos.b3.com.br/api/download/requestname"
        "?fileName=TradeInformationConsolidatedAfterHoursFile&date=2026-12-11&recaptchaToken="
    )


@pytest.mark.usefixtures("list_urls")
def test_read_returns_the_report_date() -> None:
    """``RPT_DT`` of the first row is the report date."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "RPT_DT"] == date(2026, 12, 11)


@pytest.mark.usefixtures("list_urls")
def test_read_keeps_the_financial_volume_exact() -> None:
    """``NTL_FIN_VOL`` equals the source digits."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "NTL_FIN_VOL"] == Decimal("791422.5")


@pytest.mark.usefixtures("list_urls")
def test_read_keeps_the_oscillation_exact() -> None:
    """The oscillation equals the source digits, sign included."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "OSCN_PCTG"] == Decimal("-0.05")


@pytest.mark.usefixtures("list_urls")
def test_read_types_trad_qty_as_int64() -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert str(df_out["TRAD_QTY"].dtype) == "Int64"


@pytest.mark.usefixtures("list_urls")
def test_read_returns_the_instrument_quantity() -> None:
    """``FIN_INSTRM_QTY`` of the first row is read."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    int_first_row_instrument_quantity_in_input = 6
    assert df_out.loc[0, "FIN_INSTRM_QTY"] == int_first_row_instrument_quantity_in_input


@pytest.mark.usefixtures("list_urls")
def test_read_keeps_a_missing_trade_quantity() -> None:
    """The empty ``TRAD_QTY`` cell reads as missing."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert pd.isna(df_out.loc[1, "TRAD_QTY"])


@pytest.mark.usefixtures("list_urls")
def test_read_keeps_the_adjusted_quote_exact() -> None:
    """``ADJSTD_QT`` of the second row equals its source digits."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[1, "ADJSTD_QT"] == Decimal("401.25")


@pytest.mark.usefixtures("list_urls")
def test_read_stamps_this_readers_source_key() -> None:
    """Rows carry this dataset's source key."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert set(df_out["source_key"]) == {"bdi_consolidated_trades_after_mkt"}
