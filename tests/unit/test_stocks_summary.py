"""Unit tests for the BDI daily average stocks summary reader.

The lifecycle itself is covered by ``test_base_bdi_reader``; what matters here is that this
reader **declares** the right things — endpoint, contract, dtypes, pagination mode — and that
its declarations actually produce a correct frame end to end, offline.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_STOCKS_SUMMARY
from opendata_b3.daily_bulletin import BdiStocksSummaryReader


_DATE = date(2025, 1, 2)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve one page shaped like B3's DailyAverageStocks payload.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    dict_payload = {
        "table": {
            "columns": [
                {"name": "TckrSymb"},
                {"name": "NmbrTradesDay"},
                {"name": "VlmTradedDay"},
                {"name": "ColOrder"},
            ],
            "values": [
                ["PETR4", 125_430, 1_984_223_115.42, 1],
                ["VALE3", 98_211, 1_233_004_910.10, 2],
            ],
        }
    }

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps(dict_payload).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def str_url_reader_targets_the_daily_average_stocks() -> str:
    """Arrange this case: the URL names B3's DailyAverageStocks table for the requested session.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiStocksSummaryReader(_DATE).build_url(1)


def test_reader_targets_the_daily_average_stocks_endpoint_naming_dailyaveragestocks(
    str_url_reader_targets_the_daily_average_stocks: str,
) -> None:
    """Reader targets the daily average stocks endpoint naming dailyaveragestocks."""
    str_url = str_url_reader_targets_the_daily_average_stocks

    assert "/DailyAverageStocks/" in str_url


def test_reader_targets_the_daily_average_stocks_endpoint_naming_2025_01_02_2025_01(
    str_url_reader_targets_the_daily_average_stocks: str,
) -> None:
    """Reader targets the daily average stocks endpoint naming 2025 01 02 2025 01."""
    str_url = str_url_reader_targets_the_daily_average_stocks

    assert "/2025-01-02/2025-01-02/" in str_url


def test_reader_is_declared_single_page() -> None:
    """Answering in one response, this endpoint must keep the single-page default.

    Declared explicitly as a test because getting it wrong towards ``None`` on an echoing
    endpoint multiplies the dataset — a corruption every row would survive a contract check.
    """
    assert BdiStocksSummaryReader.int_max_pages == 1


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    The frame carries the contract's columns, typed as declared, plus provenance.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiStocksSummaryReader(_DATE).read()


def test_read_returns_all_2_rows(df_out: pd.DataFrame) -> None:
    """Read returns all 2 rows."""
    assert len(df_out) == 2


@pytest.mark.parametrize("str_col", BDI_STOCKS_SUMMARY.output_columns)
def test_read_returns_the_contract_columns_typed_checking_col_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns the contract columns typed checking col for each col."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb(df_out: pd.DataFrame) -> None:
    """Read types tckr symb."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_nmbr_trades_day(df_out: pd.DataFrame) -> None:
    """Read types nmbr trades day."""
    assert str(df_out["NMBR_TRADES_DAY"].dtype) == "Int64"


def test_read_returns_decimals_in_vlm_traded_day(df_out: pd.DataFrame) -> None:
    """Read returns decimals in vlm traded day."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["VLM_TRADED_DAY"])


@pytest.fixture
def arranged_every_source_column_is_explicitly_typed(_patch_download: None) -> tuple:
    """Arrange this case: no column reaches the frame with a pandas-inferred dtype.

    The contract lists only what a consumer depends on, so a source column outside it — here
    ``COL_ORDER`` — still passes through to the datalake. If it were absent from
    ``dict_dtypes`` its type would be whatever pandas guessed from the first page's values,
    which can differ between sessions (an all-integer page vs one with a null). Typing every
    source column is what keeps the bronze schema stable across runs.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, set_source_cols, set_declared, as arranged.
    """
    df_out = BdiStocksSummaryReader(_DATE).read()
    set_provenance = set(BDI_STOCKS_SUMMARY.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = set(BdiStocksSummaryReader.dict_dtypes) | set(
        BdiStocksSummaryReader.list_decimal_cols
    )
    return df_out, set_source_cols, set_declared


def test_every_source_column_is_explicitly_typed_checking_source_cols(
    arranged_every_source_column_is_explicitly_typed: tuple,
) -> None:
    """Every source column is explicitly typed checking source cols."""
    _, set_source_cols, set_declared = arranged_every_source_column_is_explicitly_typed

    assert set_source_cols == set_declared, (
        "every column the source sends must be declared in dict_dtypes or list_decimal_cols"
    )


def test_every_source_column_is_explicitly_typed_typing_col_order(
    arranged_every_source_column_is_explicitly_typed: tuple,
) -> None:
    """Every source column is explicitly typed typing col order."""
    df_out, _, _ = arranged_every_source_column_is_explicitly_typed

    assert str(df_out["COL_ORDER"].dtype) == "Int64"


@pytest.fixture
def dict_petr_read_preserves_the_source_values(_patch_download: None) -> dict:
    """Arrange the case below.

    Values land under the right names — the positional mapping is not scrambled.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    dict
        dict_petr, as arranged.
    """
    df_out = BdiStocksSummaryReader(_DATE).read()
    return df_out[df_out["TCKR_SYMB"] == "PETR4"].iloc[0]


def test_read_preserves_the_source_values_with_nmbr_trades_day(
    dict_petr_read_preserves_the_source_values: dict,
) -> None:
    """Read preserves the source values with nmbr trades day."""
    dict_petr = dict_petr_read_preserves_the_source_values

    assert dict_petr["NMBR_TRADES_DAY"] == 125_430


def test_read_preserves_the_source_values_with_vlm_traded_day(
    dict_petr_read_preserves_the_source_values: dict,
) -> None:
    """Read preserves the source values with vlm traded day."""
    dict_petr = dict_petr_read_preserves_the_source_values

    assert dict_petr["VLM_TRADED_DAY"] == Decimal("1984223115.42")


def test_traded_volume_is_exact_not_approximate_with_vlm_traded_day_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Traded volume is exact not approximate with vlm traded day of the first row."""
    assert df_out["VLM_TRADED_DAY"].iloc[0] == Decimal("1984223115.42")


def test_traded_volume_is_exact_not_approximate_with_vlm_traded_day_of_the_first_row_2(
    df_out: pd.DataFrame,
) -> None:
    """Traded volume is exact not approximate with vlm traded day of the first row 2."""
    assert Decimal(str(df_out["VLM_TRADED_DAY"].iloc[0])) == Decimal("1984223115.42")


def test_traded_volume_is_exact_not_approximate_with_vlm_traded_day(df_out: pd.DataFrame) -> None:
    """Traded volume is exact not approximate with vlm traded day."""
    assert sum(df_out["VLM_TRADED_DAY"]) == Decimal("3217228025.52")


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_stocks_summary").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert df_out["url"].iloc[0].endswith("/1/1000")


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiStocksSummaryReader is BdiStocksSummaryReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiStocksSummaryReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiStocksSummaryReader")


def test_reader_is_exported_from_its_section_and_not_naming_bdistockssummaryreader() -> None:
    """Reader is exported from its section and not naming bdistockssummaryreader."""
    assert "BdiStocksSummaryReader" not in opendata_b3.__all__
