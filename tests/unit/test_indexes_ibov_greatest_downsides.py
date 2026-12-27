"""Unit tests for the reader of the BDI table ``IbovespaStockBiggestLow``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline against the 7 rows of the live response of session 2026-12-21,
verbatim.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_ibov_greatest_downsides import (  # noqa: E501
    BDI_INDEXES_IBOV_GREATEST_DOWNSIDES,
)
from opendata_b3.daily_bulletin import BdiIndexesIbovGreatestDownsidesReader


_DATE = date.fromisoformat("2026-12-21")
_COLUMNS = ["TckrSymb", "Cod", "Price", "OscillationDesc"]
_RAW_ROWS = (
    '[["ASAI3","ON  EJS NM",10.36,-5.73,null],'
    '["NATU3","ON  ATZ NM",4.13,-2.36,null],'
    '["MGLU3","ON      NM",8.83,-1.34,null],'
    '["BBAS3","ON      NM",14.93,-1.32,null],'
    '["BEEF3","ON      NM",3.86,-1.27,null],'
    '["RAIL3","ON      NM",15.79,-0.31,null],'
    '["MBRF3","ON      NM",18.91,-0.05,null]]'
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows at the download seam.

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


def test_reader_targets_its_table_and_reads_one_page() -> None:
    """The URL names B3's table and session; the endpoint echoes page 1, so one page."""
    str_url = BdiIndexesIbovGreatestDownsidesReader(_DATE).build_url(1)

    assert "/IbovespaStockBiggestLow/2026-12-21/2026-12-21/" in str_url
    assert BdiIndexesIbovGreatestDownsidesReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_every_row_with_the_contract_columns() -> None:
    """All 7 rows survive, the fifth unnamed value dropped, tickers as text."""
    df_out = BdiIndexesIbovGreatestDownsidesReader(_DATE).read()

    assert len(df_out) == 7
    assert list(df_out.columns[:4]) == list(BDI_INDEXES_IBOV_GREATEST_DOWNSIDES.tuple_required)
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["COD"].dtype) == "string"
    assert (df_out["source_key"] == "bdi_indexes_ibov_greatest_downsides").all()


@pytest.mark.usefixtures("_patch_download")
def test_numbers_are_exact_decimals_from_the_source_text() -> None:
    """Both numeric columns hold Decimal values equal to the source's printed digits."""
    df_out = BdiIndexesIbovGreatestDownsidesReader(_DATE).read()

    assert df_out["OSCILLATION_DESC"].iloc[-1] == Decimal("-0.05")
    for str_col in ("PRICE", "OSCILLATION_DESC"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
