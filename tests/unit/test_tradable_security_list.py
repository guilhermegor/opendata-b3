"""Unit tests for the tradable security list reader (``SecurityList{yymmdd}.zip``).

The rows are excerpts of the real ``SecurityList_261207-050002.csv`` (71-column FIX-tag header).
B3 serves a ZIP holding a ZIP with a CSV and a JSON; the wrapper is rebuilt here, JSON included,
to prove it is ignored.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.config.contracts.search_trading_session import TRADABLE_SECURITY_LIST
from opendata_b3.search_trading_session import TradableSecurityListReader


_COLUMNS = TRADABLE_SECURITY_LIST.tuple_required

_ROW_FUT = {
    "Symbol": "DI1F29",
    "SecurityID": "146687",
    "ApplID": "MBO003/MBP103/TOB203",
    "MaturityDate": "2029-01-02",
    "IssueDate": "2014-06-03",
    "ContractMultiplier": "1",
    "SettlDate": "2029-01-02",
    "MinPriceIncrement": "0.005",
    "MinOrderQty": "1",
    "MaxOrderQty": "50000",
    "SecurityValidityTimestamp": "2028-12-28 21:10:59.000",
    "OptPayoutType": "0",
    "ISINNumber": "BRBMEFD1I4K2",
    "ClearingHouseID": "14668",
}
_ROW_SPOT = {
    "Symbol": "CFSD",
    "SecurityID": "300011",
    "MaturityDate": "9999-12-31",
    "IssueDate": "1997-03-06",
    "StrikePrice": "5500.25",
    "ContractMultiplier": "100",
    "SettlDate": "9999-12-31",
    "MinPriceIncrement": "0.01",
    "SecurityValidityTimestamp": "2100-12-31 20:00:00.000",
}


def _csv(list_rows: list[dict[str, str]]) -> str:
    """Render ``list_rows`` as the quoted 71-column CSV B3 ships (blank for absent fields)."""
    list_lines = [",".join(f'"{c}"' for c in _COLUMNS)]
    list_lines += [",".join(f'"{d.get(c, "")}"' for c in _COLUMNS) for d in list_rows]
    return "\n".join(list_lines) + "\n"


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve two rows wrapped as B3 serves them: ZIP > ZIP > CSV + JSON.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("SecurityList_261207-050002.csv", _csv([_ROW_FUT, _ROW_SPOT]))
        zip_inner.writestr("SecurityList_261207-050002.json", "[]")
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("SecurityList261207.zip", buf_inner.getvalue())

    def _fake(str_url: str, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_contract_is_the_71_column_header() -> None:
    """The contract carries every header column, ``OptPayoutType`` included."""
    assert len(_COLUMNS) == 71
    assert "OptPayoutType" in _COLUMNS


def test_build_url_uses_two_digit_year_date() -> None:
    """The URL names ``SecurityList`` + yymmdd + ``.zip``."""
    str_url = TradableSecurityListReader(date(2026, 12, 7)).build_url()

    assert str_url.endswith("?filelist=SecurityList261207.zip")


def test_read_types_decimals_dates_and_keeps_all_columns(_patch_download: None) -> None:
    """Prices are Decimal, sentinels survive as dates, ids keep text, all 71 columns arrive."""
    df_out = TradableSecurityListReader(date(2026, 12, 7)).read()

    assert len(df_out) == 2
    assert set(_COLUMNS) <= set(df_out.columns)
    assert df_out["MinPriceIncrement"].tolist() == [Decimal("0.005"), Decimal("0.01")]
    assert df_out["StrikePrice"].iloc[1] == Decimal("5500.25")
    assert df_out["MaturityDate"].tolist() == [date(2029, 1, 2), date(9999, 12, 31)]
    assert df_out["ApplID"].iloc[0] == "MBO003/MBP103/TOB203"
    assert df_out["MaxOrderQty"].iloc[0] == 50000
    assert df_out["OptPayoutType"].iloc[0] == "0"
    assert df_out["NoLegs"].dtype == "Int64"
    assert df_out["PutOrCall"].dtype == "string"
