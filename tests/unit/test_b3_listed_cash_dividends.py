"""Unit tests for ``B3ListedCashDividendsReader``; shapes copied from live PETROBRAS data."""

from __future__ import annotations

import base64
from datetime import date
from decimal import Decimal
import functools
import json
from pathlib import Path

import pytest
from served_downloads import SEAM

from opendata_b3.market_data import B3ListedCashDividendsReader


_ROW = {
    "typeStock": "ON",
    "dateApproval": "06/08/2026",
    "valueCash": "0,67407131",
    "ratio": "1",
    "corporateAction": "JRS CAP PROPRIO",
    "lastDatePriorEx": "21/08/2026",
    "dateClosingPricePriorExDate": "21/08/2026",
    "closingPricePriorExDate": "49,34",
    "quotedPerShares": "1",
    "corporateActionPrice": None,
    "lastDateTimePriorEx": "2026-08-21T00:00:00",
}


def _answer(
    str_url: str,
    *,
    path_dest: Path,
    dict_rows: dict[str, int],
    list_requested: list[tuple[str, int]],
    **_kwargs: object,
) -> Path:
    dict_req = json.loads(base64.b64decode(str_url.rsplit("/", 1)[1]))
    str_name, int_page = dict_req["tradingName"], dict_req["pageNumber"]
    list_requested.append((str_name, int_page))
    int_total = dict_rows[str_name]
    dict_page = {"totalRecords": int_total, "totalPages": int_total}
    list_results = [_ROW] if int_page <= int_total else []
    path_dest.write_text(
        json.dumps({"page": dict_page, "results": list_results}), encoding="utf-8"
    )
    return path_dest


def _install(
    monkeypatch: pytest.MonkeyPatch, *, dict_rows: dict[str, int]
) -> list[tuple[str, int]]:
    """Serve ``dict_rows[name]`` rows per trading name, one row per page."""
    list_requested: list[tuple[str, int]] = []

    monkeypatch.setattr(
        SEAM, functools.partial(_answer, dict_rows=dict_rows, list_requested=list_requested)
    )
    return list_requested


def test_read_types_money_as_exact_decimal_and_dates(monkeypatch: pytest.MonkeyPatch) -> None:
    """Money reads as ``Decimal`` and dates as ``date``."""
    _install(monkeypatch, dict_rows={"PETROBRAS": 1})
    df_out = B3ListedCashDividendsReader(["PETROBRAS"]).read()
    row = df_out.iloc[0]
    assert (row["VALUE_CASH"], row["CLOSING_PRICE_PRIOR_EX_DATE"], row["DATE_APPROVAL"]) == (
        Decimal("0.67407131"),
        Decimal("49.34"),
        date(2026, 8, 6),
    )


def test_read_appends_trading_name_and_ends_by_total_pages(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Rows carry the trading name; pages stop at the total."""
    list_requested = _install(monkeypatch, dict_rows={"PETROBRAS": 2, "VALE": 1})
    df_out = B3ListedCashDividendsReader(["PETROBRAS", "VALE"]).read()
    assert (df_out["TRADING_NAME"].tolist(), list_requested) == (
        ["PETROBRAS", "PETROBRAS", "VALE"],
        [("PETROBRAS", 1), ("PETROBRAS", 2), ("VALE", 1)],
    )


def test_read_name_without_dividends_gives_typed_empty_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """No dividends gives an empty, typed frame."""
    _install(monkeypatch, dict_rows={"1461 INVEST": 0})
    df_out = B3ListedCashDividendsReader(["1461 INVEST"]).read()
    assert (len(df_out), "VALUE_CASH" in df_out.columns, "url" in df_out.columns) == (
        0,
        True,
        True,
    )


def test_init_blank_trading_names_fail_loudly() -> None:
    """A blank trading name raises at construction."""
    with pytest.raises(ValueError, match="trading_names"):
        B3ListedCashDividendsReader([])


@pytest.mark.parametrize("bad", ["PETROBRAS", ["  "]])
def test_init_bare_string_and_blank_names_fail_loudly(bad: object) -> None:
    """A bare string and a blank name are rejected, not iterated or sent."""
    with pytest.raises(ValueError, match="trading_names"):
        B3ListedCashDividendsReader(bad)


def test_raw_pages_of_two_companies_are_kept_apart(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """Two reads of different companies keep both; a name is made safe for a file."""
    _install(monkeypatch, dict_rows={"PETROBRAS": 1, "KLABIN S/A": 1})
    _ = [
        B3ListedCashDividendsReader([str_name], path_raw=tmp_path).read()
        for str_name in ("PETROBRAS", "KLABIN S/A", "PETROBRAS")
    ]
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "b3_listed_cash_dividends_KLABIN%20S%2FA_page_0001.json",
        "b3_listed_cash_dividends_PETROBRAS_page_0001.json",
    ]


def test_a_repeated_name_still_returns_every_row(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """The read yields 2 row(s)."""
    _install(monkeypatch, dict_rows={"PETROBRAS": 1})
    df_out = B3ListedCashDividendsReader(["PETROBRAS", "PETROBRAS"], path_raw=tmp_path).read()
    int_rows_of_a_name_asked_twice = 2
    assert len(df_out) == int_rows_of_a_name_asked_twice


def test_raw_pages_of_a_repeated_name_are_all_kept(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """A name listed twice is fetched twice; the second response does not replace the first."""
    _install(monkeypatch, dict_rows={"PETROBRAS": 1})
    B3ListedCashDividendsReader(["PETROBRAS", "PETROBRAS"], path_raw=tmp_path).read()
    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "b3_listed_cash_dividends_PETROBRAS+1_page_0001.json",
        "b3_listed_cash_dividends_PETROBRAS_page_0001.json",
    ]
