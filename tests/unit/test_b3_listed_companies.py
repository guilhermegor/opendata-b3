"""Unit tests for ``B3ListedCompaniesReader``; shapes copied from live 2026-12-08 data."""

from __future__ import annotations

import base64
from collections.abc import Callable
from datetime import date
import functools
import json
from pathlib import Path

import pytest
from served_downloads import serve

from opendata_b3.market_data import B3ListedCompaniesReader


def _row(int_idx: int, *, str_listing: str = "31/12/9999") -> dict[str, str]:
    return {
        "codeCVM": str(900000 + int_idx),
        "issuingCompany": "UQMU",
        "companyName": f"COMPANY {int_idx}",
        "tradingName": f"TRADING {int_idx}",
        "cnpj": "46639922000144",
        "marketIndicator": "99",
        "typeBDR": "",
        "dateListing": str_listing,
        "status": "A",
        "segment": "Não Classificados",
        "segmentEng": "Not Classified",
        "type": "7",
        "market": "",
    }


def _request(str_url: str) -> dict[str, object]:
    dict_req = json.loads(base64.b64decode(str_url.rsplit("/", 1)[1]))
    assert dict_req["language"] == "pt-br"
    return dict_req


def _refused_body(str_url: str, *, list_requested: list[int]) -> bytes:
    list_requested.append(_request(str_url)["pageNumber"])
    dict_page = {"totalRecords": None, "totalPages": None}
    return json.dumps({"page": dict_page, "results": []}).encode("utf-8")


def _paged_body(
    str_url: str, *, int_total: int, int_size: int, list_requested: list[int]
) -> bytes:
    int_page = _request(str_url)["pageNumber"]
    list_requested.append(int_page)
    list_all = [
        _row(i, str_listing="08/09/2025" if i == 0 else "31/12/9999") for i in range(int_total)
    ]
    dict_page = {"totalRecords": int_total, "totalPages": -(-int_total // int_size)}
    list_results = list_all[(int_page - 1) * int_size : int_page * int_size]
    return json.dumps({"page": dict_page, "results": list_results}).encode("utf-8")


def _mutated_body(fn_mutate: Callable[[dict[str, str]], object]) -> bytes:
    row = _row(0)
    fn_mutate(row)
    dict_out = {"page": {"totalRecords": 1, "totalPages": 1}, "results": [row]}
    return json.dumps(dict_out).encode("utf-8")


def _install(
    monkeypatch: pytest.MonkeyPatch,
    *,
    int_total: int,
    int_size: int = 2,
    bool_refuse: bool = False,
) -> list[int]:
    list_requested: list[int] = []
    fn_body = (
        functools.partial(_refused_body, list_requested=list_requested)
        if bool_refuse
        else functools.partial(
            _paged_body, int_total=int_total, int_size=int_size, list_requested=list_requested
        )
    )
    serve(monkeypatch, fn_body=fn_body)
    return list_requested


def test_read_pages_from_one_to_total_pages_never_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """Pages 1 to the total are requested, never page 0."""
    list_requested = _install(monkeypatch, int_total=5)
    df_out = B3ListedCompaniesReader().read()
    assert (list_requested, len(df_out)) == ([1, 2, 3], 5)


def test_read_listing_sentinel_becomes_null_and_real_date_parses(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``31/12/9999`` is null; real dates parse."""
    _install(monkeypatch, int_total=2)
    df_out = B3ListedCompaniesReader().read()
    assert (df_out["DATE_LISTING"].iloc[0], df_out["DATE_LISTING"].isna().iloc[1]) == (
        date(2025, 9, 8),
        True,
    )


def test_read_keeps_codes_as_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """The CVM code is text, not a number."""
    _install(monkeypatch, int_total=1)
    df_out = B3ListedCompaniesReader().read()
    assert df_out["CODE_CVM"].iloc[0] == "900000"


def test_read_refused_page_size_fails_loudly(monkeypatch: pytest.MonkeyPatch) -> None:
    """A refused page size raises instead of reading nothing."""
    _install(monkeypatch, int_total=0, bool_refuse=True)
    with pytest.raises(ValueError, match="refused pageSize"):
        B3ListedCompaniesReader().read()


@pytest.mark.parametrize(
    "fn_mutate", [lambda row: row.update(extra="x"), lambda row: row.pop("market")]
)
def test_read_unknown_or_missing_row_field_fails_loudly(
    monkeypatch: pytest.MonkeyPatch, *, fn_mutate: Callable[[dict[str, str]], object]
) -> None:
    """A row with an extra key, or without a known one, is drift."""
    serve(monkeypatch, fn_body=lambda _str_url: _mutated_body(fn_mutate))
    with pytest.raises(ValueError, match="b3_listed_companies"):
        B3ListedCompaniesReader().read()


def test_raw_pages_carry_the_source_key(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """The kept pages are named after the reader."""
    _install(monkeypatch, int_total=3)
    B3ListedCompaniesReader(path_raw=tmp_path).read()

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "b3_listed_companies_page_0001.json",
        "b3_listed_companies_page_0002.json",
    ]
