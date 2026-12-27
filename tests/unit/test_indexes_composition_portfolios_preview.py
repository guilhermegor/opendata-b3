"""Unit tests for the BDI index portfolios reader.

``_CHILDREN`` is a verbatim excerpt of the live ``PreviaQuadrimestral`` response of session
2026-12-22: three of the 34 children (``IBEP`` came empty), the first two rows of each, keeping
only the keys the reader reads. Each row is one position wider than its header.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import serve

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
    serve(
        monkeypatch,
        fn_body=lambda _url: json.dumps(
            {"table": {"columns": [], "values": [], "children": _CHILDREN}}
        ).encode("utf-8"),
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


def test_reader_targets_a_single_page_of_the_endpoint_reads_at_most_one_page() -> None:
    """Reader targets a single page of the endpoint reads at most one page."""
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


def test_read_gives_one_typed_frame_columns_are_in_the_expected_order(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame columns are in the expected order."""
    df_out, tuple_cols = arranged_read_gives_one_typed_frame_with
    assert list(df_out.columns[:6]) == list(tuple_cols)


def test_read_index_code_is_ibovespa_ibovespa_ibxx_ibxx(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read index code is ibovespa ibovespa ibxx ibxx."""
    df_out, _ = arranged_read_gives_one_typed_frame_with
    assert df_out["INDEX_CODE"].tolist() == ["IBOVESPA", "IBOVESPA", "IBXX", "IBXX"]


@pytest.mark.parametrize(("str_col", "expected"), [("TCKR_SYMB", "ABEV3"), ("CODE_TYPE", "ON")])
def test_read_gives_one_typed_frame_with_the_index_reads_each_expected_value(
    arranged_read_gives_one_typed_frame_with: tuple, *, str_col: str, expected: object
) -> None:
    """Read gives one typed frame with the index reads each expected value."""
    df_out, _ = arranged_read_gives_one_typed_frame_with
    assert df_out[str_col].iloc[0] == expected


def test_read_gives_one_typed_frame_qty_theoretical_is_typed_int64(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame qty theoretical is typed int64."""
    df_out, _ = arranged_read_gives_one_typed_frame_with
    assert df_out["QTY_THEORETICAL"].dtype.name == "Int64"


def test_read_gives_one_typed_frame_with_the_qty_theoretical_of_the_first_row_is_4043349180(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read gives one typed frame with the qty theoretical of the first row is 4043349180."""
    df_out, _ = arranged_read_gives_one_typed_frame_with
    int_first_row_theoretical_quantity_in_input = 4043349180
    assert df_out["QTY_THEORETICAL"].iloc[0] == int_first_row_theoretical_quantity_in_input


@pytest.mark.parametrize(("int_row", "expected"), [(0, Decimal("2.4498")), (2, Decimal("2.292"))])
def test_read_gives_one_typed_frame_with_reads_each_expected_value(
    arranged_read_gives_one_typed_frame_with: tuple, *, int_row: int, expected: object
) -> None:
    """Read gives one typed frame with reads each expected value."""
    df_out, _ = arranged_read_gives_one_typed_frame_with
    assert df_out["STOCK_PARTICIPATION"].iloc[int_row] == expected


def test_read_every_source_key_is_bdi_indexes_composition_portfolios_preview(
    arranged_read_gives_one_typed_frame_with: tuple,
) -> None:
    """Read every source key is bdi indexes composition portfolios preview."""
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


def test_a_session_with_every_child_empty_has_no_rows(
    df_out_a_session_with_every_child_empty: pd.DataFrame,
) -> None:
    """A session with every child empty has no rows."""
    df_out = df_out_a_session_with_every_child_empty
    assert df_out.empty


def test_a_session_with_every_child_empty_keeps_the_contract_columns(
    df_out_a_session_with_every_child_empty: pd.DataFrame,
) -> None:
    """A session with every child empty keeps the contract columns."""
    df_out = df_out_a_session_with_every_child_empty
    assert list(df_out.columns[:6]) == list(
        BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW.tuple_required
    )
