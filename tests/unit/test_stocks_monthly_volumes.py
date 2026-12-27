"""Unit tests for the BDI ``AverageChart`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_monthly_volumes import (
    BDI_STOCKS_MONTHLY_VOLUMES,
)
from opendata_b3.daily_bulletin import BdiStocksMonthlyVolumesReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "LastPric",
]
_RAW_ROWS = (
    "["
    '["2025-12-01T00:00:00","2025-12-01T00:00:00",27452.91],'
    '["2026-11-01T00:00:00","2026-11-01T00:00:00",39163.63],'
    '["2026-12-22T00:00:00","2026-12-22T00:00:00",29909.34]'
    "]"
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows from the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    serve(monkeypatch, fn_body=lambda _url: bdi_body(_COLUMNS, str_values=_RAW_ROWS))


@pytest.fixture
def str_url_reader_targets_its_table_on_a() -> str:
    """Arrange this case: the URL names B3's table for the session, and one page is read.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiStocksMonthlyVolumesReader(_DATE).build_url(1)


def test_reader_targets_its_table_on_a_single_naming_averagechart_2026_12_22_2026(
    str_url_reader_targets_its_table_on_a: str,
) -> None:
    """Reader targets its table on a single naming averagechart 2026 12 22 2026."""
    str_url = str_url_reader_targets_its_table_on_a

    assert "/AverageChart/2026-12-22/2026-12-22/" in str_url


def test_reader_targets_its_table_on_a_single_page_reads_at_most_one_page() -> None:
    """Reader targets its table on a single page reads at most one page."""
    assert BdiStocksMonthlyVolumesReader.int_max_pages == 1


@pytest.fixture
def arranged_read_returns_every_column_declared_and(_patch_download: None) -> tuple:
    """Arrange the case below.

    Each source column is typed by a declaration and the documented key is unique.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, set_source, set_declared, as arranged.
    """
    df_out = BdiStocksMonthlyVolumesReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_STOCKS_MONTHLY_VOLUMES.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiStocksMonthlyVolumesReader.dict_dtypes)
        | set(BdiStocksMonthlyVolumesReader.list_date_cols or ())
        | set(BdiStocksMonthlyVolumesReader.list_decimal_cols or ())
    )
    return df_out, set_source, set_declared


def test_read_returns_every_column_declared_and_keyed_returns_3_rows(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed returns 3 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_source_declared_and_contract_columns_are_the_same(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Source declared and contract columns are the same."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared_and

    assert set_source == set_declared == set(BDI_STOCKS_MONTHLY_VOLUMES.tuple_required)


def test_no_report_date_appears_twice(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """No report date appears twice."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert not df_out.duplicated(["RPT_DT"]).any()


def test_read_returns_every_column_declared_and_keyed_stamps_the_source_key(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed stamps the source key."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert (df_out["source_key"] == "bdi_stocks_monthly_volumes").all()


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: the source quirk documented on the page survives the read.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiStocksMonthlyVolumesReader(_DATE).read()


def test_the_ticker_column_holds_the_same_month_as_the_report_date(df_out: pd.DataFrame) -> None:
    """The ticker column holds the same month as the report date."""
    assert df_out["TCKR_SYMB"].tolist() == df_out["RPT_DT"].tolist()


def test_both_date_columns_hold_the_month_rpt_dt_of_the_last_row_is_2026_12_22(
    df_out: pd.DataFrame,
) -> None:
    """Both date columns hold the month rpt dt of the last row is 2026 12 22."""
    assert df_out["RPT_DT"].iloc[-1] == date(2026, 12, 22)


def test_both_date_columns_hold_the_month_last_pric_of_the_first_row_is_27452_91(
    df_out: pd.DataFrame,
) -> None:
    """Both date columns hold the month last pric of the first row is 27452 91."""
    assert df_out["LAST_PRIC"].iloc[0] == Decimal("27452.91")
