"""Unit tests for the theoretical-portfolio readers (IBOV, IBRA, IBXL).

Row shapes are copied from live ``GetPortfolioDay`` responses (2026-12-08): pt-BR numbers,
fixed-width ``type``, ``segment``/``partAcum`` always null.
"""

from __future__ import annotations

import base64
from datetime import date
from decimal import Decimal
from functools import partial
import json
from pathlib import Path

import pytest
from served_downloads import serve

from opendata_b3.market_data import (
    IbovTheoreticalPortfolioReader,
    IbraTheoreticalPortfolioReader,
    Ibrx50TheoreticalPortfolioReader,
)


_HEADER = {
    "date": "08/12/26",
    "text": "Quantidade Teórica Total",
    "part": "100,000",
    "partAcum": None,
    "textReductor": "Redutor",
    "reductor": "387.524.523,57429261",
    "theoricalQty": "107.227.765.143",
}


def _row(int_idx: int) -> dict[str, object]:
    return {
        "segment": None,
        "cod": f"AAAA{int_idx}",
        "asset": f"ASSET {int_idx}",
        "type": "ON      NM",
        "part": "0,567",
        "partAcum": None,
        "theoricalQty": "478.975.645",
    }


def _answer_page(
    str_url: str, *, int_total: int, int_declared: int, list_requested: list[int]
) -> bytes:
    """Answer one page of 120 rows and note which page was asked for.

    Parameters
    ----------
    str_url : str
        Requested URL, whose last segment is the base64 request.
    int_total : int
        Rows that exist.
    int_declared : int
        Total the payload declares.
    list_requested : list of int
        Receives the page number.

    Returns
    -------
    bytes
        The JSON document.
    """
    int_page = json.loads(base64.b64decode(str_url.rsplit("/", 1)[1]))["pageNumber"]
    list_requested.append(int_page)
    list_all = [_row(idx) for idx in range(int_total)]
    dict_page = {
        "pageNumber": int_page,
        "pageSize": 120,
        "totalRecords": int_declared,
        "totalPages": -(-int_total // 120),
    }
    dict_body = {
        "page": dict_page,
        "header": _HEADER,
        "results": list_all[(int_page - 1) * 120 : int_page * 120],
    }
    return json.dumps(dict_body).encode("utf-8")


def _install(
    monkeypatch: pytest.MonkeyPatch, *, int_total: int, int_declared: int | None = None
) -> list[int]:
    """Serve ``int_total`` rows in pages of 120; return the list of requested pages."""
    list_requested: list[int] = []
    serve(
        monkeypatch,
        fn_body=partial(
            _answer_page,
            int_total=int_total,
            int_declared=int_total if int_declared is None else int_declared,
            list_requested=list_requested,
        ),
    )
    return list_requested


@pytest.fixture
def arranged_ibra_pages_until_declared_total_is(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: iBRA's 148 rows come from two pages, not the first one only.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        list_requested, df_out, as arranged.
    """
    list_requested = _install(monkeypatch, int_total=148)
    df_out = IbraTheoreticalPortfolioReader().read()
    return list_requested, df_out


def test_ibra_requests_both_pages_in_order(
    arranged_ibra_pages_until_declared_total_is: tuple,
) -> None:
    """Ibra requests both pages in order."""
    list_requested, _ = arranged_ibra_pages_until_declared_total_is

    assert list_requested == [1, 2]


def test_ibra_pages_until_declared_total_is_reached_returns_148_rows(
    arranged_ibra_pages_until_declared_total_is: tuple,
) -> None:
    """Ibra pages until declared total is reached returns 148 rows."""
    _, df_out = arranged_ibra_pages_until_declared_total_is
    int_rows_of_every_ibra_page = 148
    assert len(df_out) == int_rows_of_every_ibra_page


def test_every_row_is_stamped_with_the_ibra_index(
    arranged_ibra_pages_until_declared_total_is: tuple,
) -> None:
    """Every row is stamped with the ibra index."""
    _, df_out = arranged_ibra_pages_until_declared_total_is
    assert df_out["INFERIDO_INDICE"].eq("IBRA").all()


@pytest.fixture
def arranged_reader_types_weights_as_decimal_and(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: weights are exact Decimal, counts Int64, the date a date.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_out, row, as arranged.
    """
    _install(monkeypatch, int_total=76)
    df_out = IbovTheoreticalPortfolioReader().read()
    row = df_out.iloc[0]
    return df_out, row


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("PART", Decimal("0.567")),
        ("REDUCTOR", Decimal("387524523.57429261")),
        ("DATE", date(2026, 12, 8)),
    ],
)
def test_reader_types_weights_as_decimal_and_counts_as_int_reads_each_expected_value(
    arranged_reader_types_weights_as_decimal_and: tuple, *, str_col: str, expected: object
) -> None:
    """Reader types weights as decimal and counts as int reads each expected value."""
    _, row = arranged_reader_types_weights_as_decimal_and
    assert row[str_col] == expected


@pytest.mark.parametrize(
    ("str_col", "expected"), [("THEORICAL_QTY", 478975645), ("HEADER_THEORICAL_QTY", 107227765143)]
)
def test_reader_types_the_theoretical_quantities_as_int(
    arranged_reader_types_weights_as_decimal_and: tuple, *, str_col: str, expected: object
) -> None:
    """The row and header theoretical quantities are read as integers."""
    _, row = arranged_reader_types_weights_as_decimal_and
    assert row[str_col] == expected


def test_reader_types_weights_as_decimal_and_counts_as_int_theoretical_qty_is_typed_int64(
    arranged_reader_types_weights_as_decimal_and: tuple,
) -> None:
    """Reader types weights as decimal and counts as int theoretical qty is typed int64."""
    df_out, _ = arranged_reader_types_weights_as_decimal_and
    assert str(df_out["THEORICAL_QTY"].dtype) == "Int64"


def test_reader_types_weights_as_decimal_and_counts_as_int_type_is_on_nm(
    arranged_reader_types_weights_as_decimal_and: tuple,
) -> None:
    """Reader types weights as decimal and counts as int type is on nm."""
    _, row = arranged_reader_types_weights_as_decimal_and
    assert row["TYPE"] == "ON NM"


def test_reader_types_weights_as_decimal_and_counts_as_int_part_acum_is_missing(
    arranged_reader_types_weights_as_decimal_and: tuple,
) -> None:
    """Reader types weights as decimal and counts as int part acum is missing."""
    df_out, _ = arranged_reader_types_weights_as_decimal_and
    assert df_out["PART_ACUM"].isna().all()


def test_reader_raises_when_rows_differ_from_declared_total(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A row count short of totalRecords is an error."""
    _install(monkeypatch, int_total=50, int_declared=148)
    with pytest.raises(ValueError, match="totalRecords=148"):
        Ibrx50TheoreticalPortfolioReader().read()


def test_raw_pages_of_two_indexes_are_kept_apart(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """IBOV and IBRA in one directory keep their own pages."""
    _install(monkeypatch, int_total=3)
    IbovTheoreticalPortfolioReader(path_raw=tmp_path).read()
    IbraTheoreticalPortfolioReader(path_raw=tmp_path).read()

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "theoretical_portfolio_ibov_page_0001.json",
        "theoretical_portfolio_ibra_page_0001.json",
    ]
