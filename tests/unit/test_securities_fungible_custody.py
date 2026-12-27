"""Unit tests for the BDI ``FugibleCustody`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.securities_fungible_custody import (
    BDI_SECURITIES_FUNGIBLE_CUSTODY,
)
from opendata_b3.daily_bulletin import BdiSecuritiesFungibleCustodyReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "SbscrptnDeadline",
    "DeadlineAssgnmnt",
    "TckrSymb",
    "IsinOrigin",
    "IsinRight",
    "IsinSbscrptn",
]
_RAW_ROWS = (
    "["
    '["2026-12-28T00:00:00","2026-12-28T00:00:00","CAPIT\u00c2NIA LOG\u00cdSTICA FDO DE INV IMOB - RESP LIM","BRCPLGCTF006 127","BRCPLGD04M13 127","BRCPLGR07M14 128",null],'  # noqa: E501
    '["2026-12-28T00:00:00","2026-12-28T00:00:00","HCO CURITIBA I FUNDO DE INVES IMOB RESP LIM","BRHCTBCTF007 100","BRHCTBD01M13 100","BRHCTBR04M14 101",null]'  # noqa: E501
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
    return BdiSecuritiesFungibleCustodyReader(_DATE).build_url(1)


def test_reader_targets_its_table_on_a_single_naming_fugiblecustody_2026_12_22_2026(
    str_url_reader_targets_its_table_on_a: str,
) -> None:
    """Reader targets its table on a single naming fugiblecustody 2026 12 22 2026."""
    str_url = str_url_reader_targets_its_table_on_a

    assert "/FugibleCustody/2026-12-22/2026-12-22/" in str_url


def test_reader_targets_its_table_on_a_single_page_reads_at_most_one_page() -> None:
    """Reader targets its table on a single page reads at most one page."""
    assert BdiSecuritiesFungibleCustodyReader.int_max_pages == 1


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
    df_out = BdiSecuritiesFungibleCustodyReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_SECURITIES_FUNGIBLE_CUSTODY.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiSecuritiesFungibleCustodyReader.dict_dtypes)
        | set(BdiSecuritiesFungibleCustodyReader.list_date_cols or ())
        | set(BdiSecuritiesFungibleCustodyReader.list_decimal_cols or ())
    )
    return df_out, set_source, set_declared


def test_read_returns_every_column_declared_and_keyed_returns_2_rows(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed returns 2 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_source_declared_and_contract_columns_are_the_same(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Source declared and contract columns are the same."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared_and

    assert set_source == set_declared == set(BDI_SECURITIES_FUNGIBLE_CUSTODY.tuple_required)


def test_no_right_isin_appears_twice(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """No right isin appears twice."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert not df_out.duplicated(["ISIN_RIGHT"]).any()


def test_read_returns_every_column_declared_and_keyed_stamps_the_source_key(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed stamps the source key."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert (df_out["source_key"] == "bdi_securities_fungible_custody").all()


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
    return BdiSecuritiesFungibleCustodyReader(_DATE).read()


def test_text_dates_become_dates_and_isins_sbscrptn_deadline_of_the_first_row_is_2026_12_28(
    df_out: pd.DataFrame,
) -> None:
    """Text dates become dates and isins sbscrptn deadline of the first row is 2026 12 28."""
    assert df_out["SBSCRPTN_DEADLINE"].iloc[0] == date(2026, 12, 28)


def test_read_isin_origin_of_the_first_row_is_brcplgctf006_127(df_out: pd.DataFrame) -> None:
    """Read isin origin of the first row is brcplgctf006 127."""
    assert df_out["ISIN_ORIGIN"].iloc[0] == "BRCPLGCTF006 127"
