"""Unit tests for ``BdiConsolidatedTradesAfterMktReader``.

The token flow and CSV envelope are covered by ``test_consolidated_trades.py`` (shared base);
here only what is specific to the after-hours file is checked, offline.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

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
    list_out: list[str] = []

    def _fake(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        list_out.append(str_url)
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        if "requestname" in str_url:
            path_dest.write_text(_REQUEST_JSON, encoding="utf-8")
        else:
            path_dest.write_text(f"Status do Arquivo: Final\n{_HEADER}\n{_ROWS}", encoding="utf-8")
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)
    return list_out


def test_read_requests_the_after_hours_file(list_urls: list[str]) -> None:
    """The request names the after-hours file, not the regular-session one."""
    BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()

    assert list_urls[0] == (
        "https://arquivos.b3.com.br/api/download/requestname"
        "?fileName=TradeInformationConsolidatedAfterHoursFile&date=2026-12-11&recaptchaToken="
    )


def test_read_returns_the_report_date(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "RPT_DT"] == date(2026, 12, 11)


def test_read_keeps_the_financial_volume_exact(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "NTL_FIN_VOL"] == Decimal("791422.5")


def test_read_keeps_the_oscillation_exact(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "OSCN_PCTG"] == Decimal("-0.05")


def test_read_types_trad_qty_as_int64(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert str(df_out["TRAD_QTY"].dtype) == "Int64"


def test_read_returns_the_instrument_quantity(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[0, "FIN_INSTRM_QTY"] == 6


def test_read_keeps_a_missing_trade_quantity(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert pd.isna(df_out.loc[1, "TRAD_QTY"])


def test_read_keeps_the_adjusted_quote_exact(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert df_out.loc[1, "ADJSTD_QT"] == Decimal("401.25")


def test_read_stamps_this_readers_source_key(list_urls: list[str]) -> None:
    """Dates, Decimals and Int64 come out typed; empty cells stay null."""
    df_out = BdiConsolidatedTradesAfterMktReader(date(2026, 12, 11)).read()
    assert set(df_out["source_key"]) == {"bdi_consolidated_trades_after_mkt"}
