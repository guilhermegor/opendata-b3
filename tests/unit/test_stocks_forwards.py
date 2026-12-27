"""Unit tests for the BDI ``ForwardMarket`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_forwards import (
    BDI_STOCKS_FORWARDS,
)
from opendata_b3.daily_bulletin import BdiStocksForwardsReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "TckrSymb",
    "Company",
    "Cod",
    "Term",
    "Opening",
    "Minimum",
    "Maximum",
    "Average",
    "Closing",
    "Oscillation",
    "PchPric",
    "SlPric",
    "Num",
    "TradQty",
    "Offers",
    "Trades",
]
_RAW_ROWS = (
    "["
    '["ABEV3T","AMBEV S/A","ON  EDJ",62,15.22,15.22,15.23,15.22,15.23,null,null,null,2,900,null,null,null],'  # noqa: E501
    '["ACWI11T","XPETFACWI","CI",181,19.23,19.23,19.24,19.23,19.24,null,null,null,2,313200,null,null,null]'  # noqa: E501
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
    return BdiStocksForwardsReader(_DATE).build_url(1)


def test_reader_targets_its_table_on_a_single_naming_forwardmarket_2026_12_22_2026(
    str_url_reader_targets_its_table_on_a: str,
) -> None:
    """Reader targets its table on a single naming forwardmarket 2026 12 22 2026."""
    str_url = str_url_reader_targets_its_table_on_a

    assert "/ForwardMarket/2026-12-22/2026-12-22/" in str_url


@pytest.mark.usefixtures("str_url_reader_targets_its_table_on_a")
def test_reader_targets_its_table_on_a_single_page_with_max_pages() -> None:
    """Reader targets its table on a single page with max pages."""
    assert BdiStocksForwardsReader.int_max_pages == 1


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
    df_out = BdiStocksForwardsReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_STOCKS_FORWARDS.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiStocksForwardsReader.dict_dtypes)
        | set(BdiStocksForwardsReader.list_date_cols or ())
        | set(BdiStocksForwardsReader.list_decimal_cols or ())
    )
    return df_out, set_source, set_declared


def test_read_returns_every_column_declared_and_keyed_with_2_rows(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with 2 rows."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert len(df_out) == 2


def test_read_returns_every_column_declared_and_keyed_checking_source(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed checking source."""
    _, set_source, set_declared = arranged_read_returns_every_column_declared_and

    assert set_source == set_declared == set(BDI_STOCKS_FORWARDS.tuple_required)


def test_read_returns_every_column_declared_and_with_not_df_out_duplicated_tckr(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and with not df out duplicated tckr."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert not df_out.duplicated(["TCKR_SYMB", "TERM"]).any()


def test_read_returns_every_column_declared_and_keyed_with_the_source_key(
    arranged_read_returns_every_column_declared_and: tuple,
) -> None:
    """Read returns every column declared and keyed with the source key."""
    df_out, _, _ = arranged_read_returns_every_column_declared_and

    assert (df_out["source_key"] == "bdi_stocks_forwards").all()


@pytest.mark.usefixtures("_patch_download")
def test_null_columns_stay_null() -> None:
    """The source quirk documented on the page survives the read."""
    df_out = BdiStocksForwardsReader(_DATE).read()

    for str_col in ("OSCILLATION", "PCH_PRIC", "SL_PRIC", "OFFERS", "TRADES"):
        assert df_out[str_col].isna().all()
