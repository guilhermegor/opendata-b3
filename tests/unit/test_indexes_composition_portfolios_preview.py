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


def test_reader_targets_a_single_page_of_the_endpoint() -> None:
    """Page 2 echoes page 1, so one page of ``PreviaQuadrimestral`` is read."""
    str_url = BdiIndexesCompositionPortfoliosPreviewReader(_DATE).build_url(1)

    assert str_url.endswith("/PreviaQuadrimestral/2026-12-22/2026-12-22/1/1000")
    assert BdiIndexesCompositionPortfoliosPreviewReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_gives_one_typed_frame_with_the_index_of_each_row() -> None:
    """The filled children are stacked under B3's index code; the empty one adds nothing."""
    df_out = BdiIndexesCompositionPortfoliosPreviewReader(_DATE).read()

    tuple_cols = BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW.tuple_required
    assert list(df_out.columns[:6]) == list(tuple_cols)
    assert df_out["INDEX_CODE"].tolist() == ["IBOVESPA", "IBOVESPA", "IBXX", "IBXX"]
    assert df_out["TCKR_SYMB"].iloc[0] == "ABEV3"
    assert df_out["CODE_TYPE"].iloc[0] == "ON"
    assert df_out["QTY_THEORETICAL"].dtype.name == "Int64"
    assert df_out["QTY_THEORETICAL"].iloc[0] == 4043349180
    assert df_out["STOCK_PARTICIPATION"].iloc[0] == Decimal("2.4498")
    assert df_out["STOCK_PARTICIPATION"].iloc[2] == Decimal("2.292")
    assert (df_out["source_key"] == "bdi_indexes_composition_portfolios_preview").all()


@pytest.mark.usefixtures("_patch_download")
def test_a_session_with_every_child_empty_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """2026-12-24 (holiday) sent the 34 children, all without rows."""
    monkeypatch.setattr(f"{__name__}._CHILDREN", [{**d, "values": []} for d in _CHILDREN])

    df_out = BdiIndexesCompositionPortfoliosPreviewReader(date(2026, 12, 24)).read()

    assert df_out.empty
    assert list(df_out.columns[:6]) == list(
        BDI_INDEXES_COMPOSITION_PORTFOLIOS_PREVIEW.tuple_required
    )
