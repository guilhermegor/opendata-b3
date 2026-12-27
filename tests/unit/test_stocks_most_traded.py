"""Unit tests for the reader of the BDI table ``InCash``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline against the 6 rows of the live response of session 2026-12-01,
verbatim.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_most_traded import (  # noqa: E501
    BDI_STOCKS_MOST_TRADED,
)
from opendata_b3.daily_bulletin import BdiStocksMostTradedReader


_DATE = date.fromisoformat("2026-12-01")
_COLUMNS = ["TckrSymb", "Cod", "VlmTradedDay", "Participation"]
_RAW_ROWS = (
    '[["ITUB4","PN  EJ  N1",954275.162,3.160971845503926,null],'
    '["PETR4","PN      N2",2213302.964,7.331416171528092,null],'
    '["BBAS3","ON      NM",1248733.441,4.136344952400886,null],'
    '["B3SA3","ON      NM",1042065.854,3.4517725670984247,null],'
    '["VALE3","ON      NM",900934.589,2.9842848099504984,null],'
    '["BBDC4","PN      N1",865861.319,3.227668919462322,null]]'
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
    return BdiStocksMostTradedReader(_DATE).build_url(1)


def test_reader_targets_its_table_and_reads_one_page_naming_incash_2026_12_01_2026(
    str_url_reader_targets_its_table_and_reads: str,
) -> None:
    """Reader targets its table and reads one page naming incash 2026 12 01 2026."""
    str_url = str_url_reader_targets_its_table_and_reads

    assert "/InCash/2026-12-01/2026-12-01/" in str_url


def test_reader_targets_its_table_and_reads_one_page_reads_at_most_one_page() -> None:
    """Reader targets its table and reads one page reads at most one page."""
    assert BdiStocksMostTradedReader.int_max_pages == 1


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: all 6 rows survive, the fifth unnamed value dropped, tickers as text.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiStocksMostTradedReader(_DATE).read()


def test_read_returns_every_row_with_the_contract_columns_returns_6_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row with the contract columns returns 6 rows."""
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_read_returns_every_row_columns_are_the_contract_in_order(df_out: pd.DataFrame) -> None:
    """Read returns every row columns are the contract in order."""
    assert list(df_out.columns[:4]) == list(BDI_STOCKS_MOST_TRADED.tuple_required)


@pytest.mark.parametrize("str_col", ["TCKR_SYMB", "COD"])
def test_read_returns_every_row_types_each_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """Read returns every row types each column."""
    assert str(df_out[str_col].dtype) == "string"


def test_read_returns_every_row_every_source_key_is_bdi_stocks_most_traded(
    df_out: pd.DataFrame,
) -> None:
    """Read returns every row every source key is bdi stocks most traded."""
    assert (df_out["source_key"] == "bdi_stocks_most_traded").all()


def test_numbers_are_exact_decimals_from_the_vlm_traded_day_of_the_second_row_is_2213302_964(
    df_out: pd.DataFrame,
) -> None:
    """Numbers are exact decimals from the vlm traded day of the second row is 2213302 964."""
    assert df_out["VLM_TRADED_DAY"].iloc[1] == Decimal("2213302.964")


@pytest.mark.parametrize("str_col", ["VLM_TRADED_DAY", "PARTICIPATION"])
def test_numbers_are_exact_decimals_from_the_source_each_col_holds_only_decimals(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Numbers are exact decimals from the source each col holds only decimals."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
