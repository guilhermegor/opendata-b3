"""Unit tests for the reader of the BDI table ``InCashMarketBiggestHighs``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline against the 11 rows of the live response of session 2026-12-01,
verbatim.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.equities_greatest_upsides import (  # noqa: E501
    BDI_EQUITIES_GREATEST_UPSIDES,
)
from opendata_b3.daily_bulletin import BdiEquitiesGreatestUpsidesReader


_DATE = date.fromisoformat("2026-12-01")
_COLUMNS = ["TckrSymb", "Cod", "Price", "Oscillation"]
_RAW_ROWS = (
    '[["IGTI3","ON      N1",3.4,12.95,null],'
    '["HBOR3","ON",1.25,13.63,null],'
    '["B1SX34","DRN",71.47,14.09,null],'
    '["APTO11","CI  ER",6.06,15.09,null],'
    '["G1LW34","DRN",164.4,15.74,null],'
    '["RBDS11","CI",1.75,16.66,null],'
    '["GFSA12","BNS ORD NM",0.07,16.66,null],'
    '["C1RB34","DRN",26.52,20.87,null],'
    '["B2YN34","DRN",30.72,24.12,null],'
    '["MAPT4","PN",2.9,31.81,null],'
    '["PPLA11","UNT",64.7,69.81,null]]'
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows at the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    serve(monkeypatch, fn_body=lambda _url: bdi_body(_COLUMNS, str_values=_RAW_ROWS))


@pytest.fixture
def str_url_reader_targets_its_table_and_reads() -> str:
    """Arrange the case below.

    The URL names B3's table and session; the endpoint echoes page 1, so one page.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiEquitiesGreatestUpsidesReader(_DATE).build_url(1)


def test_reader_targets_its_table_and_naming_incashmarketbiggesthighs_2026_12_01(
    str_url_reader_targets_its_table_and_reads: str,
) -> None:
    """Reader targets its table and naming incashmarketbiggesthighs 2026 12 01."""
    str_url = str_url_reader_targets_its_table_and_reads

    assert "/InCashMarketBiggestHighs/2026-12-01/2026-12-01/" in str_url


def test_reader_targets_its_table_and_reads_one_page_reads_at_most_one_page() -> None:
    """Reader targets its table and reads one page reads at most one page."""
    assert BdiEquitiesGreatestUpsidesReader.int_max_pages == 1


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: all 11 rows survive, the fifth unnamed value dropped, tickers as text.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiEquitiesGreatestUpsidesReader(_DATE).read()


def test_read_returns_every_row_with_the_contract_columns_returns_11_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns returns 11 rows."""
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_read_returns_every_row_columns_are_the_contract_in_order(df_out: pd.DataFrame) -> None:
    """Read returns every row columns are the contract in order."""
    assert list(df_out.columns[:4]) == list(BDI_EQUITIES_GREATEST_UPSIDES.tuple_required)


@pytest.mark.parametrize("str_col", ["TCKR_SYMB", "COD"])
def test_read_returns_every_row_types_each_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """Read returns every row types each column."""
    assert str(df_out[str_col].dtype) == "string"


def test_read_returns_every_row_every_source_key_is_bdi_equities_greatest_upsides(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row every source key is bdi equities greatest upsides."""
    assert (df_out["source_key"] == "bdi_equities_greatest_upsides").all()


def test_numbers_are_exact_decimals_from_the_source_oscillation_of_the_last_row_is_69_81(
    df_out: pd.DataFrame,
) -> None:
    """Numbers are exact decimals from the source oscillation of the last row is 69 81."""
    assert df_out["OSCILLATION"].iloc[-1] == Decimal("69.81")


@pytest.mark.parametrize("str_col", ["PRICE", "OSCILLATION"])
def test_numbers_are_exact_decimals_from_the_source_each_col_holds_only_decimals(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Numbers are exact decimals from the source each col holds only decimals."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
