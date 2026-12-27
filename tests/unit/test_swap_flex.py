"""Unit tests for the BDI ``SwapFlex`` reader.

The rows are verbatim excerpts of B3's live answer for session 2026-12-14.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.swap_flex import (
    BDI_SWAP_FLEX,
)
from opendata_b3.daily_bulletin import BdiSwapFlexReader


_DATE = date(2026, 12, 14)
_COLUMNS = [
    "TckrSymb",
    "DueDate",
    "NmbrBusinesses",
    "NationalVol",
    "AvrgDailyRate",
]
_RAW_ROWS = (
    "["
    '["DI1 x IAP","2035-05-15T00:00:00",1,300000,7.1,null],'
    '["DI1 x PRE","2033-12-14T00:00:00",1,300000,13.2,null],'
    '["DI1 x PRE","2035-01-02T00:00:00",6,950000,14.0405,null],'
    '["DI1 x PRE","2036-10-24T00:00:00",1,100000,19.6,null],'
    '["DI1 x PRE","2036-12-11T00:00:00",2,700000,17.4,null],'
    '["DI1 x PRE","2036-12-15T00:00:00",8,1538400,16.6607,null],'
    '["DI1 x PRE","2041-12-16T00:00:00",2,500000,13.222,null]'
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
    str_url = BdiSwapFlexReader(_DATE).build_url(1)

    assert "/SwapFlex/2026-12-14/2026-12-14/" in str_url
    assert BdiSwapFlexReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_column_declared() -> None:
    """Each source column is typed by a declaration and the provenance key is stamped."""
    df_out = BdiSwapFlexReader(_DATE).read()
    set_source = set(df_out.columns) - set(BDI_SWAP_FLEX.PROVENANCE_COLUMNS)
    set_declared = (
        set(BdiSwapFlexReader.dict_dtypes)
        | set(BdiSwapFlexReader.list_date_cols or ())
        | set(BdiSwapFlexReader.list_decimal_cols or ())
    )

    assert len(df_out) == 7
    assert set_source == set_declared == set(BDI_SWAP_FLEX.tuple_required)
    assert not df_out.duplicated(["TCKR_SYMB", "DUE_DATE"]).any()
    assert (df_out["source_key"] == "bdi_swap_flex").all()


@pytest.mark.usefixtures("_patch_download")
def test_both_swap_names_are_published_as_served() -> None:
    """``DI1 x PRE`` and ``DI1 x IAP`` stay text; the maturity is a date."""
    df_out = BdiSwapFlexReader(_DATE).read()

    assert set(df_out["TCKR_SYMB"]) == {"DI1 x PRE", "DI1 x IAP"}
    df_iap = df_out[df_out["TCKR_SYMB"] == "DI1 x IAP"]
    assert df_iap["DUE_DATE"].tolist() == [date(2035, 5, 15)]
    assert df_iap["AVRG_DAILY_RATE"].tolist() == [Decimal("7.1")]


@pytest.mark.usefixtures("_patch_download")
def test_session_without_trades_returns_an_empty_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """A session with no rows gives no rows and the contract's columns (synthetic)."""
    monkeypatch.setattr(f"{__name__}._RAW_ROWS", "[]")

    df_out = BdiSwapFlexReader(_DATE).read()

    assert df_out.empty
    assert set(BDI_SWAP_FLEX.tuple_required) <= set(df_out.columns)
