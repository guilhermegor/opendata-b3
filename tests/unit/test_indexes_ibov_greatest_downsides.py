"""Unit tests for the reader of the BDI table ``IbovespaStockBiggestLow``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline against the 7 rows of the live response of session 2026-12-21,
verbatim.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ibov_greatest_downsides import (  # noqa: E501
    BDI_INDEXES_IBOV_GREATEST_DOWNSIDES,
)
from opendata_b3.daily_bulletin import BdiIndexesIbovGreatestDownsidesReader


_DATE = date.fromisoformat("2026-12-21")
_COLUMNS = ["TckrSymb", "Cod", "Price", "OscillationDesc"]
_RAW_ROWS = (
    '[["ASAI3","ON  EJS NM",10.36,-5.73,null],'
    '["NATU3","ON  ATZ NM",4.13,-2.36,null],'
    '["MGLU3","ON      NM",8.83,-1.34,null],'
    '["BBAS3","ON      NM",14.93,-1.32,null],'
    '["BEEF3","ON      NM",3.86,-1.27,null],'
    '["RAIL3","ON      NM",15.79,-0.31,null],'
    '["MBRF3","ON      NM",18.91,-0.05,null]]'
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
    return BdiIndexesIbovGreatestDownsidesReader(_DATE).build_url(1)


def test_reader_targets_its_table_and_naming_ibovespastockbiggestlow_2026_12_21_2026(
    str_url_reader_targets_its_table_and_reads: str,
) -> None:
    """Reader targets its table and naming ibovespastockbiggestlow 2026 12 21 2026."""
    str_url = str_url_reader_targets_its_table_and_reads

    assert "/IbovespaStockBiggestLow/2026-12-21/2026-12-21/" in str_url


def test_reader_targets_its_table_and_reads_one_page_reads_at_most_one_page() -> None:
    """Reader targets its table and reads one page reads at most one page."""
    assert BdiIndexesIbovGreatestDownsidesReader.int_max_pages == 1


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: all 7 rows survive, the fifth unnamed value dropped, tickers as text.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiIndexesIbovGreatestDownsidesReader(_DATE).read()


def test_read_returns_every_row_with_the_contract_columns_returns_7_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns returns 7 rows."""
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_read_returns_every_row_columns_are_the_contract_in_order(df_out: pd.DataFrame) -> None:
    """Read returns every row columns are the contract in order."""
    assert list(df_out.columns[:4]) == list(BDI_INDEXES_IBOV_GREATEST_DOWNSIDES.tuple_required)


@pytest.mark.parametrize("str_col", ["TCKR_SYMB", "COD"])
def test_read_returns_every_row_types_each_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """Read returns every row types each column."""
    assert str(df_out[str_col].dtype) == "string"


def test_read_returns_every_row_every_source_key_is_bdi_indexes_ibov_greatest_downsides(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row every source key is bdi indexes ibov greatest downsides."""
    assert (df_out["source_key"] == "bdi_indexes_ibov_greatest_downsides").all()


def test_numbers_are_exact_decimals_from_the_oscillation_desc_of_the_last_row_is_minus_0_05(
    df_out: pd.DataFrame,
) -> None:
    """Numbers are exact decimals from the oscillation desc of the last row is minus 0 05."""
    assert df_out["OSCILLATION_DESC"].iloc[-1] == Decimal("-0.05")


@pytest.mark.parametrize("str_col", ["PRICE", "OSCILLATION_DESC"])
def test_numbers_are_exact_decimals_from_the_source_each_col_holds_only_decimals(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Numbers are exact decimals from the source each col holds only decimals."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
