"""Unit tests for the BDI ``AverageChart`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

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

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            f'{{"table": {{"columns": {str_columns}, "values": {_RAW_ROWS}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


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


@pytest.mark.usefixtures("str_url_reader_targets_its_table_on_a")
def test_reader_targets_its_table_on_a_single_page_with_max_pages() -> None:
    """Reader targets its table on a single page with max pages."""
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


def test_read_returns_every_column_declared_and_keyed_with_3_rows(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with 3 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert len(df_out) == 3


def test_read_returns_every_column_declared_and_keyed_checking_source(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed checking source."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared_and

    assert set_source == set_declared == set(BDI_STOCKS_MONTHLY_VOLUMES.tuple_required)


def test_read_returns_every_column_declared_and_keyed_with_not_df_out_duplicated_rpt(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with not df out duplicated rpt."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert not df_out.duplicated(["RPT_DT"]).any()


def test_read_returns_every_column_declared_and_keyed_with_the_source_key(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with the source key."""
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


def test_both_date_columns_hold_the_month_with_the_tckr_symb_rpt_dt_values(
    df_out: pd.DataFrame,
) -> None:
    """Both date columns hold the month with the tckr symb rpt dt values."""
    assert df_out["TCKR_SYMB"].tolist() == df_out["RPT_DT"].tolist()


def test_both_date_columns_hold_the_month_with_rpt_dt_of_the_last_row(
    df_out: pd.DataFrame,
) -> None:
    """Both date columns hold the month with rpt dt of the last row."""
    assert df_out["RPT_DT"].iloc[-1] == date(2026, 12, 22)


def test_both_date_columns_hold_the_month_with_last_pric_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Both date columns hold the month with last pric of the first row."""
    assert df_out["LAST_PRIC"].iloc[0] == Decimal("27452.91")
