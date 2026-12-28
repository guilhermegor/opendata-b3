"""Unit tests for the historical-sigma reader.

Row shapes are copied from the live ``GetListVolatilities`` response (2026-12-08): pt-BR
numbers, fixed-width ``serie``, an Ibovespa row with empty ``code``/``serie``.
"""

from __future__ import annotations

import base64
from decimal import Decimal
from functools import partial
import json
from pathlib import Path

import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_files import HistoricalSigmaReader


_STD_KEYS = [f"standardDeviation{months}" for months in (1, 3, 6, 12)]
_VOL_KEYS = [f"annualizedVolatility{months}" for months in (1, 3, 6, 12)]


def _row(int_idx: int) -> dict[str, object]:
    dict_row: dict[str, object] = {
        "code": f"AAAA{int_idx}",
        "tradingName": f"ASSET {int_idx}",
        "serie": "ON      NM",
    }
    dict_row.update(dict.fromkeys(_STD_KEYS, "0,0174928556845"))
    dict_row.update(dict.fromkeys(_VOL_KEYS, "27,77"))
    return dict_row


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
    dict_body = {"page": dict_page, "results": list_all[(int_page - 1) * 120 : int_page * 120]}
    return json.dumps(dict_body).encode("utf-8")


def _install(
    monkeypatch: pytest.MonkeyPatch, *, int_total: int, int_declared: int | None = None
) -> list[int]:
    """Serve ``int_total`` rows in pages of 120; return the requested pages."""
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
def arranged_pages_until_declared_total(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: 447 rows come from four pages, not the first one only.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        list_requested, df_out, as arranged.
    """
    list_requested = _install(monkeypatch, int_total=447)
    df_out = HistoricalSigmaReader().read()
    return list_requested, df_out


def test_all_four_pages_are_requested_in_order(
    arranged_pages_until_declared_total: tuple,
) -> None:
    """All four pages are requested in order."""
    list_requested, _ = arranged_pages_until_declared_total

    assert list_requested == [1, 2, 3, 4]


def test_pages_until_declared_total_returns_447_rows(
    arranged_pages_until_declared_total: tuple,
) -> None:
    """Pages until declared total returns 447 rows."""
    _, df_out = arranged_pages_until_declared_total
    int_rows_of_every_fixture_page = 447
    assert len(df_out) == int_rows_of_every_fixture_page


@pytest.fixture
def df_out_values_are_exact_decimals_and_serie(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: pt-BR text becomes ``Decimal`` (scale kept) and padding collapses.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _install(monkeypatch, int_total=3)
    return HistoricalSigmaReader().read()


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("STANDARD_DEVIATION1", Decimal("0.0174928556845")),
        ("ANNUALIZED_VOLATILITY12", Decimal("27.77")),
    ],
)
def test_values_are_exact_decimals_and_reads_each_expected_value(
    df_out_values_are_exact_decimals_and_serie: pd.DataFrame, *, str_col: str, expected: object
) -> None:
    """Values are exact decimals and reads each expected value."""
    df_out = df_out_values_are_exact_decimals_and_serie
    assert df_out[str_col].iloc[0] == expected


def test_values_are_exact_decimals_and_serie_is_trimmed_serie_of_the_first_row_is_on_nm(
    df_out_values_are_exact_decimals_and_serie: pd.DataFrame,
) -> None:
    """Values are exact decimals and serie is trimmed serie of the first row is on nm."""
    df_out = df_out_values_are_exact_decimals_and_serie
    assert df_out["SERIE"].iloc[0] == "ON NM"


def test_read_names_the_code_trading_name_and_deviation_columns(
    df_out_values_are_exact_decimals_and_serie: pd.DataFrame,
) -> None:
    """Read names the code trading name and deviation columns."""
    df_out = df_out_values_are_exact_decimals_and_serie

    assert {"CODE", "TRADING_NAME", "STANDARD_DEVIATION6"} <= set(df_out.columns)


def test_declared_total_mismatch_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A short read cannot pass as a complete snapshot."""
    _install(monkeypatch, int_total=5, int_declared=9)
    with pytest.raises(ValueError, match="totalRecords"):
        HistoricalSigmaReader().read()


@pytest.fixture
def df_out() -> pd.DataFrame:
    """Arrange this case: a key B3 adds does not break the read, and is null where a row lacks it.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return HistoricalSigmaReader._to_frame([_row(0), {**_row(1), "novoCampo": "x"}])


def test_added_key_flows_through_as_text_novo_campo_is_typed_string(df_out: pd.DataFrame) -> None:
    """Added key flows through as text novo campo is typed string."""
    assert df_out["NOVO_CAMPO"].dtype == "string"


def test_added_key_flows_through_as_text_novo_campo_is_true_false(df_out: pd.DataFrame) -> None:
    """Added key flows through as text novo campo is true false."""
    assert df_out["NOVO_CAMPO"].isna().tolist() == [True, False]


def test_added_key_flows_through_as_text_novo_campo_of_the_second_row_is_x(
    df_out: pd.DataFrame,
) -> None:
    """Added key flows through as text novo campo of the second row is x."""
    assert df_out["NOVO_CAMPO"].iloc[1] == "x"


def test_missing_key_raises() -> None:
    """A removed key fails loudly, even on one row, instead of reading as null."""
    dict_row = _row(1)
    del dict_row["annualizedVolatility12"]
    with pytest.raises(ContractError, match="annualizedVolatility12"):
        HistoricalSigmaReader._to_frame([_row(0), dict_row])


def test_null_value_is_kept() -> None:
    """A key that is present with a null value is data, not drift."""
    df_out = HistoricalSigmaReader._to_frame([{**_row(0), "annualizedVolatility12": None}])
    assert df_out["ANNUALIZED_VOLATILITY12"].isna().all()


def test_json_number_raises() -> None:
    """``27.77`` as a number would become 2777 if its dot were read as a thousands separator."""
    with pytest.raises(ContractError, match="pt-BR text"):
        HistoricalSigmaReader._to_frame([{**_row(0), "annualizedVolatility1": 27.77}])


@pytest.mark.parametrize("str_value", ["27.77", "1,234.56", "-"])
def test_non_br_text_raises(str_value: str) -> None:
    """Dot-decimal text must not be read with its dot as a thousands separator."""
    with pytest.raises(ContractError, match="pt-BR text"):
        HistoricalSigmaReader._to_frame([{**_row(0), "annualizedVolatility1": str_value}])


@pytest.fixture
def df_out_2() -> pd.DataFrame:
    """Arrange this case: a thousands dot is dropped; a blank cell is missing, not an error.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return HistoricalSigmaReader._to_frame(
        [{**_row(0), "annualizedVolatility1": "1.234,56", "annualizedVolatility3": " "}]
    )


def test_thousands_and_blank_annualized_volatility1_of_the_first_row_is_1234_56(
    df_out_2: pd.DataFrame,
) -> None:
    """Thousands and blank annualized volatility1 of the first row is 1234 56."""
    df_out = df_out_2
    assert df_out["ANNUALIZED_VOLATILITY1"].iloc[0] == Decimal("1234.56")


def test_thousands_and_blank_annualized_volatility3_is_missing(df_out_2: pd.DataFrame) -> None:
    """Thousands and blank annualized volatility3 is missing."""
    df_out = df_out_2
    assert df_out["ANNUALIZED_VOLATILITY3"].isna().all()


def test_raw_pages_carry_the_source_key(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """A second read of this dateless table replaces its own pages."""
    _install(monkeypatch, int_total=121)
    HistoricalSigmaReader(path_raw=tmp_path).read()
    HistoricalSigmaReader(path_raw=tmp_path).read()

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "historical_sigma_page_0001.json",
        "historical_sigma_page_0002.json",
    ]
