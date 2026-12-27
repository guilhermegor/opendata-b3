"""Unit tests for the BDI ``IOPV`` reader.

The rows are verbatim excerpts of B3's live answers: ``AGRI`` and ``AUAU`` of 2026-12-22,
``GENB`` of 2026-12-02 and ``FIND`` of 2026-12-11, the two shapes with no number.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import bdi_body, serve

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ochl import (
    BDI_INDEXES_OCHL,
)
from opendata_b3.daily_bulletin import BdiIndexesOchlReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "TckrSymb",
    "Opening",
    "Minimum",
    "Average",
    "Maximum",
    "Closing",
    "Oscillation",
]
_RAW_ROWS = (
    "["
    '["AGRI",39.3,38.4,38.66,39.3,38.6,"-1.78",null],'
    '["AUAU",5.39,5.29,5.42,5.48,5.4,"-2.87",null],'
    '["GENB",20.43,20.3,20.41,20.5,20.38,"=",null],'
    '["FIND",159.39,159.18,159.96,161.39,159.42,"-",null]'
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
    return BdiIndexesOchlReader(_DATE).build_url(1)


def test_reader_targets_its_table_on_a_single_page_naming_iopv_2026_12_22_2026(
    str_url_reader_targets_its_table_on_a: str,
) -> None:
    """Reader targets its table on a single page naming iopv 2026 12 22 2026."""
    str_url = str_url_reader_targets_its_table_on_a

    assert "/IOPV/2026-12-22/2026-12-22/" in str_url


def test_reader_targets_its_table_on_a_single_page_reads_at_most_one_page() -> None:
    """Reader targets its table on a single page reads at most one page."""
    assert BdiIndexesOchlReader.int_max_pages == 1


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
    df_out = BdiIndexesOchlReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_INDEXES_OCHL.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiIndexesOchlReader.dict_dtypes)
        | set(BdiIndexesOchlReader.list_date_cols or ())
        | set(BdiIndexesOchlReader.list_decimal_cols or ())
    )
    return df_out, set_source, set_declared


def test_read_returns_every_column_declared_and_keyed_returns_4_rows(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed returns 4 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and
    assert len(df_out) == len(json.loads(_RAW_ROWS))


def test_source_declared_and_contract_columns_are_the_same(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Source declared and contract columns are the same."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared_and

    assert set_source == set_declared == set(BDI_INDEXES_OCHL.tuple_required)


def test_no_ticker_appears_twice(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """No ticker appears twice."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert not df_out.duplicated(["TCKR_SYMB"]).any()


def test_read_returns_every_column_declared_and_keyed_stamps_the_source_key(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed stamps the source key."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert (df_out["source_key"] == "bdi_indexes_ochl").all()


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
    return BdiIndexesOchlReader(_DATE).read()


def test_oscillation_keeps_the_signs_and_placeholders_as_text(df_out: pd.DataFrame) -> None:
    """Oscillation keeps the signs and placeholders as text."""
    assert df_out["OSCILLATION"].tolist() == ["-1.78", "-2.87", "=", "-"]


def test_oscillation_stays_the_source_text_closing_of_the_first_row_is_38_6(
    df_out: pd.DataFrame,
) -> None:
    """Oscillation stays the source text closing of the first row is 38 6."""
    assert df_out["CLOSING"].iloc[0] == Decimal("38.6")
