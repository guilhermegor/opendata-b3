"""Unit tests for the BDI ``AverageChart`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-22.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_monthly_volumes import (
    BDI_STOCKS_MONTHLY_VOLUMES,
)
from opendata_b3.daily_bulletin import BdiStocksMonthlyVolumesReader


_DATE = date(2026, 12, 22)
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "LastPric",
]
_RAW_ROWS = (
    "["
    '["2025-12-01T00:00:00","2025-12-01T00:00:00",27452.91],'
    '["2026-11-01T00:00:00","2026-11-01T00:00:00",39163.63],'
    '["2026-12-22T00:00:00","2026-12-22T00:00:00",29909.34]'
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
    str_url = BdiStocksMonthlyVolumesReader(_DATE).build_url(1)

    assert "/AverageChart/2026-12-22/2026-12-22/" in str_url
    assert BdiStocksMonthlyVolumesReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_column_declared_and_keyed() -> None:
    """Each source column is typed by a declaration and the documented key is unique."""
    df_out = BdiStocksMonthlyVolumesReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_STOCKS_MONTHLY_VOLUMES.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiStocksMonthlyVolumesReader.dict_dtypes)
        | set(BdiStocksMonthlyVolumesReader.list_date_cols or ())
        | set(BdiStocksMonthlyVolumesReader.list_decimal_cols or ())
    )

    assert len(df_out) == 3
    assert set_source == set_declared == set(BDI_STOCKS_MONTHLY_VOLUMES.tuple_required)
    assert not df_out.duplicated(["RPT_DT"]).any()
    assert (df_out["source_key"] == "bdi_stocks_monthly_volumes").all()


@pytest.mark.usefixtures("_patch_download")
def test_both_date_columns_hold_the_month() -> None:
    """The source quirk documented on the page survives the read."""
    df_out = BdiStocksMonthlyVolumesReader(_DATE).read()

    assert df_out["TCKR_SYMB"].tolist() == df_out["RPT_DT"].tolist()
    assert df_out["RPT_DT"].iloc[-1] == date(2026, 12, 22)
    assert df_out["LAST_PRIC"].iloc[0] == Decimal("27452.91")
