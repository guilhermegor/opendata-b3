"""Unit tests for the BDI ``StocksOperationSummary`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.operations_summary import (
    BDI_OPERATIONS_SUMMARY,
)
from opendata_b3.daily_bulletin import BdiOperationsSummaryReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "TckrSymb",
    "NmbrTradesDay",
    "ThousandTitles",
    "Part1",
    "ValueInThousand",
    "Part2",
    "OrderCol",
]
_RAW_ROWS = (
    "["
    '["LOTE PADRAO ",1597204,993253,54.92,15700554.17,72.23,0,null],'
    '["TOTAL A VISTA ",3008134,1075665,59.48,18676316.42,85.92,3,null],'
    '["TOTAL GERAL ",3577364,1808379,100,21736860.58,100,16,null],'
    '["PARTIC BALC\u00c3O ORGANIZADO",12,2,0,85.65,0,20,null]'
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
    return BdiOperationsSummaryReader(_DATE).build_url(1)


def test_reader_targets_its_table_on_a_naming_stocksoperationsummary_2026_12_22_2026(
    str_url_reader_targets_its_table_on_a: str,
) -> None:
    """Reader targets its table on a naming stocksoperationsummary 2026 12 22 2026."""
    str_url = str_url_reader_targets_its_table_on_a

    assert "/StocksOperationSummary/2026-12-22/2026-12-22/" in str_url


@pytest.mark.usefixtures("str_url_reader_targets_its_table_on_a")
def test_reader_targets_its_table_on_a_single_page_with_max_pages() -> None:
    """Reader targets its table on a single page with max pages."""
    assert BdiOperationsSummaryReader.int_max_pages == 1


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
    df_out = BdiOperationsSummaryReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_OPERATIONS_SUMMARY.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiOperationsSummaryReader.dict_dtypes)
        | set(BdiOperationsSummaryReader.list_date_cols or ())
        | set(BdiOperationsSummaryReader.list_decimal_cols or ())
    )
    return df_out, set_source, set_declared


def test_read_returns_every_column_declared_and_keyed_with_4_rows(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with 4 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert len(df_out) == 4


def test_read_returns_every_column_declared_and_keyed_checking_source(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed checking source."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared_and

    assert set_source == set_declared == set(BDI_OPERATIONS_SUMMARY.tuple_required)


def test_read_returns_every_column_declared_and_with_not_df_out_duplicated_tckr(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and with not df out duplicated tckr."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert not df_out.duplicated(["TCKR_SYMB"]).any()


def test_read_returns_every_column_declared_and_keyed_with_the_source_key(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with the source key."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert (df_out["source_key"] == "bdi_operations_summary").all()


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
    return BdiOperationsSummaryReader(_DATE).read()


def test_names_are_published_as_served_with_tckr_symb_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Names are published as served with tckr symb of the first row."""
    assert df_out["TCKR_SYMB"].iloc[0] == "LOTE PADRAO "


def test_names_are_published_as_served_with_value_in_thousand_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Names are published as served with value in thousand of the first row."""
    assert df_out["VALUE_IN_THOUSAND"].iloc[0] == Decimal("15700554.17")
