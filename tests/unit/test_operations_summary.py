"""Unit tests for the BDI ``StocksOperationSummary`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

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


def test_reader_targets_its_table_on_a_single_page() -> None:
    """The URL names B3's table for the session, and one page is read."""
    str_url = BdiOperationsSummaryReader(_DATE).build_url(1)

    assert "/StocksOperationSummary/2026-12-22/2026-12-22/" in str_url
    assert BdiOperationsSummaryReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_column_declared_and_keyed() -> None:
    """Each source column is typed by a declaration and the documented key is unique."""
    df_out = BdiOperationsSummaryReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_OPERATIONS_SUMMARY.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiOperationsSummaryReader.dict_dtypes)
        | set(BdiOperationsSummaryReader.list_date_cols or ())
        | set(BdiOperationsSummaryReader.list_decimal_cols or ())
    )

    assert len(df_out) == 4
    assert set_source == set_declared == set(BDI_OPERATIONS_SUMMARY.tuple_required)
    assert not df_out.duplicated(["TCKR_SYMB"]).any()
    assert (df_out["source_key"] == "bdi_operations_summary").all()


@pytest.mark.usefixtures("_patch_download")
def test_names_are_published_as_served() -> None:
    """The source quirk documented on the page survives the read."""
    df_out = BdiOperationsSummaryReader(_DATE).read()

    assert df_out["TCKR_SYMB"].iloc[0] == "LOTE PADRAO "
    assert df_out["VALUE_IN_THOUSAND"].iloc[0] == Decimal("15700554.17")
