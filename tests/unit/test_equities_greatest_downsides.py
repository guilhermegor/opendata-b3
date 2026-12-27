"""Unit tests for the BDI cash-market greatest downsides reader (``InCashMarketBiggestLow``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows of a live
response (session 2026-12-10). The excerpt keeps the source's irregularity: each row carries a
fifth value with no column.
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
from opendata_b3._internal.config.contracts import BDI_EQUITIES_GREATEST_DOWNSIDES
from opendata_b3.daily_bulletin import BdiEquitiesGreatestDownsidesReader


_DATE = date(2026, 12, 10)
_COLUMNS = ["TckrSymb", "Cod", "Price", "OscillationDesc"]
_RAW_ROWS = (
    '[["F2VR34","DRN",2.33,-29.17,null],'
    '["GFSA12","BNS ORD NM",0.05,-28.57,null],'
    '["HCST11","CI",31.4,-18.56,null],'
    '["XRXB34","DRN",4,-11.11,null]]'
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows for every page number, as the real endpoint does.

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
def str_url_reader_targets_the_in_cash_market() -> str:
    """Arrange the case below.

    The URL names B3's InCashMarketBiggestLow table for the requested session.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiEquitiesGreatestDownsidesReader(_DATE).build_url(1)


def test_reader_targets_the_in_cash_market_biggest_low_naming_incashmarketbiggestlow(
    str_url_reader_targets_the_in_cash_market: str,
) -> None:
    """Reader targets the in cash market biggest low naming incashmarketbiggestlow."""
    str_url = str_url_reader_targets_the_in_cash_market

    assert "/InCashMarketBiggestLow/" in str_url


def test_reader_targets_the_in_cash_market_biggest_low_naming_2026_12_10_2026_12(
    str_url_reader_targets_the_in_cash_market: str,
) -> None:
    """Reader targets the in cash market biggest low naming 2026 12 10 2026 12."""
    str_url = str_url_reader_targets_the_in_cash_market

    assert "/2026-12-10/2026-12-10/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiEquitiesGreatestDownsidesReader.int_max_pages == 1


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: four rows, four distinct tickers.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiEquitiesGreatestDownsidesReader(_DATE).read()


def test_read_returns_each_row_once_keyed_by_ticker_with_4_rows(df_out: pd.DataFrame) -> None:
    """Read returns each row once keyed by ticker with 4 rows."""
    assert len(df_out) == 4


def test_read_returns_each_row_once_keyed_by_ticker_with_not_df_out_duplicated_tckr(
    df_out: pd.DataFrame,
) -> None:
    """Read returns each row once keyed by ticker with not df out duplicated tckr."""
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.parametrize("str_col", BDI_EQUITIES_GREATEST_DOWNSIDES.output_columns)
def test_read_returns_the_contract_columns_typed_checking_col_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns the contract columns typed checking col for each col."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb(df_out: pd.DataFrame) -> None:
    """Read types tckr symb."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_cod(df_out: pd.DataFrame) -> None:
    """Read types cod."""
    assert str(df_out["COD"].dtype) == "string"


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()
    set_provenance = set(BDI_EQUITIES_GREATEST_DOWNSIDES.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiEquitiesGreatestDownsidesReader.dict_dtypes)
        | set(BdiEquitiesGreatestDownsidesReader.list_date_cols or ())
        | set(BdiEquitiesGreatestDownsidesReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


def test_price_and_oscillation_are_exact_decimals_with_price_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Price and oscillation are exact decimals with price of the second row."""
    assert df_out["PRICE"].iloc[1] == Decimal("0.05")


def test_price_and_oscillation_are_exact_with_oscillation_desc_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Price and oscillation are exact with oscillation desc of the first row."""
    assert df_out["OSCILLATION_DESC"].iloc[0] == Decimal("-29.17")


def test_price_and_oscillation_are_exact_decimals_with_decimal_values_in_price(
    df_out: pd.DataFrame,
) -> None:
    """Price and oscillation are exact decimals with decimal values in price."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PRICE"])


def test_price_and_oscillation_are_exact_with_decimal_values_in_oscillation_desc(
    df_out: pd.DataFrame,
) -> None:
    """Price and oscillation are exact with decimal values in oscillation desc."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["OSCILLATION_DESC"])


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_equities_greatest_downsides").all()


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiEquitiesGreatestDownsidesReader is BdiEquitiesGreatestDownsidesReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiEquitiesGreatestDownsidesReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiEquitiesGreatestDownsidesReader")


@pytest.fixture
def df_out_decimals_come_from_source_text_not(
    _patch_download: None, *, monkeypatch: pytest.MonkeyPatch
) -> pd.DataFrame:
    """Arrange the case below.

    A trailing zero and 18 significant digits survive; a float round-trip would lose both.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["X","DRN",10.50,-0.123456789012345678,null]]',
    )
    return BdiEquitiesGreatestDownsidesReader(_DATE).read()


def test_decimals_come_from_source_text_not_a_float_with_price_of_the_first_row(
    df_out_decimals_come_from_source_text_not: pd.DataFrame,
) -> None:
    """Decimals come from source text not a float with price of the first row."""
    df_out = df_out_decimals_come_from_source_text_not

    assert str(df_out["PRICE"].iloc[0]) == "10.50"


def test_decimals_come_from_source_text_not_a_float_with_price_of_the_first_row_2(
    df_out_decimals_come_from_source_text_not: pd.DataFrame,
) -> None:
    """Decimals come from source text not a float with price of the first row 2."""
    df_out = df_out_decimals_come_from_source_text_not

    assert df_out["PRICE"].iloc[0].as_tuple().exponent == -2


def test_decimals_come_from_source_text_not_a_with_oscillation_desc_of_the_first_row(
    df_out_decimals_come_from_source_text_not: pd.DataFrame,
) -> None:
    """Decimals come from source text not a with oscillation desc of the first row."""
    df_out = df_out_decimals_come_from_source_text_not

    assert df_out["OSCILLATION_DESC"].iloc[0] == Decimal("-0.123456789012345678")
