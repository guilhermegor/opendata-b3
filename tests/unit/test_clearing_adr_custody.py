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

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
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


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiClearingAdrCustodyReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's Custody table for the requested session."""
    str_url = BdiClearingAdrCustodyReader(_DATE).build_url(1)
    assert "/Custody/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's Custody table for the requested session."""
    str_url = BdiClearingAdrCustodyReader(_DATE).build_url(1)
    assert "/2026-12-09/2026-12-09/" in str_url


@pytest.mark.parametrize("str_col", BDI_CLEARING_ADR_CUSTODY.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries exactly the three source columns, typed, plus provenance."""
    assert str_col in df_out.columns


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """The frame carries exactly the three source columns, typed, plus provenance."""
    assert len(df_out) == 3


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries exactly the three source columns, typed, plus provenance."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_qty_stocks_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries exactly the three source columns, typed, plus provenance."""
    assert str(df_out["QTY_STOCKS"].dtype) == "Int64"


def test_read_keeps_the_qty_stocks_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries exactly the three source columns, typed, plus provenance."""
    assert df_out["QTY_STOCKS"].iloc[0] == 902806351


def test_read_keeps_the_type_value_of_row_1(df_out: pd.DataFrame) -> None:
    """``TYPE`` is kept exactly as sent, padding included, so no source value is altered."""
    assert df_out["TYPE"].iloc[1] == "ON      NM"


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """``TYPE`` is kept exactly as sent, padding included, so no source value is altered."""
    assert not df_out.duplicated(["TCKR_SYMB", "TYPE"]).any()


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key."""
    assert (df_out["source_key"] == "bdi_clearing_adr_custody").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the root exports no readers."""
    assert daily_bulletin.BdiClearingAdrCustodyReader is BdiClearingAdrCustodyReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the root exports no readers."""
    assert "BdiClearingAdrCustodyReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the root exports no readers."""
    assert not hasattr(opendata_b3, "BdiClearingAdrCustodyReader")
