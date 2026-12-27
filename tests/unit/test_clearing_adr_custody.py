"""Unit tests for the BDI equities in custody for the ADR program reader (``Custody``).

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline, against rows excerpted from a live response (session 2026-12-09). The excerpt
keeps the source's irregularities: the header names three columns while each row carries a
fourth, unnamed, ``null`` position, and the share class is space-padded text.
"""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import BDI_CLEARING_ADR_CUSTODY
from opendata_b3.daily_bulletin import BdiClearingAdrCustodyReader


_DATE = date(2026, 12, 9)
_COLUMNS = ["TckrSymb", "Type", "QtyStocks"]
_ROWS = [
    ["AMBEV S.A.", "ON", 902806351, None],
    ["AXIA ENERGIA S.A.", "ON      NM", 46893945, None],
    ["AXIA ENERGIA S.A.", "PNC ATZ NM", 1776666, None],
]


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as one page, like the live endpoint.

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
        dict_table = {"columns": [{"name": str_n} for str_n in _COLUMNS], "values": _ROWS}
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_reader_targets_the_custody_endpoint() -> None:
    """The URL names B3's Custody table for the requested session."""
    str_url = BdiClearingAdrCustodyReader(_DATE).build_url(1)

    assert "/Custody/" in str_url
    assert "/2026-12-09/2026-12-09/" in str_url


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries exactly the three source columns, typed, plus provenance."""
    df_out = BdiClearingAdrCustodyReader(_DATE).read()

    for str_col in BDI_CLEARING_ADR_CUSTODY.output_columns:
        assert str_col in df_out.columns
    assert len(df_out) == 3
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["QTY_STOCKS"].dtype) == "Int64"
    assert df_out["QTY_STOCKS"].iloc[0] == 902806351


@pytest.mark.usefixtures("_patch_download")
def test_share_class_keeps_the_source_padding() -> None:
    """``TYPE`` is kept exactly as sent, padding included, so no source value is altered."""
    df_out = BdiClearingAdrCustodyReader(_DATE).read()

    assert df_out["TYPE"].iloc[1] == "ON      NM"
    assert not df_out.duplicated(["TCKR_SYMB", "TYPE"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key."""
    df_out = BdiClearingAdrCustodyReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_clearing_adr_custody").all()


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the root exports no readers."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiClearingAdrCustodyReader is BdiClearingAdrCustodyReader
    assert "BdiClearingAdrCustodyReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiClearingAdrCustodyReader")
