"""Unit tests for the BDI index portfolios reader.

``_CHILDREN`` is a verbatim excerpt of the live ``PreviaQuadrimestral`` response of session
2026-12-22: three of the 34 children (``IBEP`` came empty), the first two rows of each, keeping
only the keys the reader reads. Each row is one position wider than its header.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_composition_portfolios_preview import (  # noqa: E501
    BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW,
)
from opendata_b3.daily_bulletin import BdiIndexesCompositionPortfoliosPreviewReader


_DATE = date(2026, 12, 22)
_CHILDREN = [
    {
        "name": "OficialWalletIbovespa",
        "friendlyName": "IBOVESPA",
        "columns": [
            {"name": "TckrSymb"},
            {"name": "Stock"},
            {"name": "CodeType"},
            {"name": "QtyTheoretical"},
            {"name": "StockParticipation"},
        ],
        "values": [
            ["ABEV3", "AMBEV S/A", "ON", 4043349180, 2.4498, None],
            ["ALOS3", "ALLOS", "ON      NM", 478975645, 0.5311, None],  # codespell:ignore
        ],
    },
    {
        "name": "OficialWalletIbrx",
        "friendlyName": "IBXX",
        "columns": [
            {"name": "TckrSymb"},
            {"name": "Stock"},
            {"name": "CodeType"},
            {"name": "QtyTheoretical"},
            {"name": "StockParticipation"},
        ],
        "values": [
            ["ABEV3", "AMBEV S/A", "ON", 4043349180, 2.292, None],
            ["ALOS3", "ALLOS", "ON      NM", 478975645, 0.4969, None],  # codespell:ignore
        ],
    },
    {
        "name": "OficialWalletIBEP",
        "friendlyName": "IBEP",
        "columns": [
            {"name": "TckrSymb"},
            {"name": "Stock"},
            {"name": "CodeType"},
            {"name": "QtyTheoretical"},
            {"name": "StockParticipation"},
        ],
        "values": [],
    },
]


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as the single page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        dict_table = {"columns": [], "values": [], "children": _CHILDREN}
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def str_url_reader_targets_a_single_page_of() -> str:
    """Arrange this case: page 2 echoes page 1, so one page of ``PreviaQuadrimestral`` is read.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiIndexesCompositionPortfoliosPreviewReader(_DATE).build_url(1)


def test_reader_targets_a_single_page_ending_in_previaquadrimestral_2026_12_22_2026(
    str_url_reader_targets_a_single_page_of: str,
) -> None:
    """Reader targets a single page ending in previaquadrimestral 2026 12 22 2026."""
    str_url = str_url_reader_targets_a_single_page_of

    assert str_url.endswith("/PreviaQuadrimestral/2026-12-22/2026-12-22/1/1000")


@pytest.mark.usefixtures("str_url_reader_targets_a_single_page_of")
def test_reader_targets_a_single_page_of_the_endpoint_with_max_pages() -> None:
    """Reader targets a single page of the endpoint with max pages."""
    assert BdiIndexesCompositionPortfoliosPreviewReader.int_max_pages == 1


@pytest.fixture
def arranged_read_gives_one_typed_frame_with(_patch_download: None) -> tuple:
    """Arrange the case below.

    The filled children are stacked under B3's index code; the empty one adds nothing.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, tuple_cols, as arranged.
    """
    df_out = BdiIndexesCompositionPortfoliosPreviewReader(_DATE).read()
    tuple_cols = BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW.tuple_required
    return df_out, tuple_cols


def test_read_gives_one_typed_frame_with_the_index_of_each_with_the_columns_in_order(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the index of each with the columns in order."""
    df_out, tuple_cols = arranged_read_gives_one_typed_frame_with

    assert list(df_out.columns[:6]) == list(tuple_cols)


def test_read_gives_one_typed_frame_with_the_index_of_with_the_index_code_values(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the index of with the index code values."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["INDEX_CODE"].tolist() == ["IBOVESPA", "IBOVESPA", "IBXX", "IBXX"]


def test_read_gives_one_typed_frame_with_the_index_with_tckr_symb_of_the_first_row(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the index with tckr symb of the first row."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["TCKR_SYMB"].iloc[0] == "ABEV3"


def test_read_gives_one_typed_frame_with_the_index_with_code_type_of_the_first_row(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the index with code type of the first row."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["CODE_TYPE"].iloc[0] == "ON"


def test_read_gives_one_typed_frame_with_the_index_of_each_typing_qty_theoretical(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the index of each typing qty theoretical."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["QTY_THEORETICAL"].dtype.name == "Int64"


def test_read_gives_one_typed_frame_with_the_with_qty_theoretical_of_the_first_row(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the with qty theoretical of the first row."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["QTY_THEORETICAL"].iloc[0] == 4043349180


def test_read_gives_one_typed_frame_with_with_stock_participation_of_the_first_row(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with with stock participation of the first row."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["STOCK_PARTICIPATION"].iloc[0] == Decimal("2.4498")


def test_read_gives_one_typed_frame_with_with_stock_participation_of_the_third_row(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with with stock participation of the third row."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert df_out["STOCK_PARTICIPATION"].iloc[2] == Decimal("2.292")


def test_read_gives_one_typed_frame_with_the_index_of_each_row_with_the_source_key(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the index of each row with the source key."""
    df_out, _ = arranged_read_gives_one_typed_frame_with

    assert (df_out["source_key"] == "bdi_indexes_composition_portfolios_preview").all()


@pytest.fixture
def df_out_a_session_with_every_child_empty(
    _patch_download: None, *, monkeypatch: pytest.MonkeyPatch
) -> pd.DataFrame:
    """Arrange this case: 2026-12-24 (holiday) sent the 34 children, all without rows.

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
    monkeypatch.setattr(f"{__name__}._CHILDREN", [{**d, "values": []} for d in _CHILDREN])
    return BdiIndexesCompositionPortfoliosPreviewReader(date(2026, 12, 24)).read()


def test_a_session_with_every_child_empty_is_an_empty_contract_frame_with_no_rows(
    df_out_a_session_with_every_child_empty: pd.DataFrame,
) -> None:
    """A session with every child empty is an empty contract frame with no rows."""
    df_out = df_out_a_session_with_every_child_empty

    assert df_out.empty


def test_a_session_with_every_child_empty_is_an_empty_with_the_columns_in_order(
    df_out_a_session_with_every_child_empty: pd.DataFrame,
) -> None:
    """A session with every child empty is an empty with the columns in order."""
    df_out = df_out_a_session_with_every_child_empty

    assert list(df_out.columns[:6]) == list(
        BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW.tuple_required
    )
