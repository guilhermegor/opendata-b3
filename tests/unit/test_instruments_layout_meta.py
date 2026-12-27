"""Unit tests for the BVBG.028 UP2DATA instruments-layout metadata reader.

The reader downloads B3's ``BVBG.028 para UP2DATA.xlsx`` and parses its
``InstrumentsConsolidatedFile`` sheet into a typed layout snapshot (one row per field: the field
name, its tag abbreviation, the canonical column name, cardinality, data type, XML path) with
provenance. These tests mock the download with a **synthetic** minimal XLSX shaped like the real
sheet — a title row, a header row, then a few field rows and a trailing blank — so the parse is
pinned without the live 227 KB asset.

The synthetic rows end in a blank one.

The synthetic sheet has the title in row 0 and the header in row 1. The trailing blank row is
dropped, the canonical column derives from the tag abbreviation (matching the instruments contract)
and provenance travels with the snapshot.
"""

from __future__ import annotations

import io

from _fakes import run_all
import openpyxl
import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3.search_trading_session import InstrumentsLayoutMetaReader


_HEADER = [
    "Coluna",
    "Campo",
    "Abreviação do Campo",
    "Card.",
    "Tipo de Dado",
    "Detalhe do Tipo de Dado",
    "Descrição",
    "Campo no BVBG.028",
    "Exemplo UP2DATA",
    "Exemplo BVBG.028",
    "Observações",
]
_ROWS = [
    [1, "ReportDate", "RptDt", "[1..1]", "ISODate", "date", "", "<RptParams>", "2022", "", ""],
    [
        2,
        "TickerSymbol",
        "TckrSymb",
        "[1..1]",
        "TickerIdentifier",
        "",
        "",
        "<EqtyInf>",
        "B3SA3",
        "",
        "",
    ],
    [16, "CFICode", "CFICd", "[1..1]", "Max6Text", "", "", "<EqtyInf>", "FFFCSX", "", ""],
    [None, None, None, None, None, None, None, None, None, None, None],
]


def _workbook_bytes() -> bytes:
    """Build the synthetic UP2DATA workbook: a sheet title row, the header row, the field rows.

    Returns
    -------
    bytes
        The XLSX file.
    """
    cls_wb = openpyxl.Workbook()
    cls_ws = cls_wb.active
    cls_ws.title = "InstrumentsConsolidatedFile"
    run_all(map(cls_ws.append, [["InstrumentsConsolidatedFile"], _HEADER, *_ROWS]))
    cls_buffer = io.BytesIO()
    cls_wb.save(cls_buffer)
    return cls_buffer.getvalue()


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Patch the download seam to drop a synthetic UP2DATA XLSX where the reader expects it."""
    bytes_book = _workbook_bytes()
    serve(monkeypatch, fn_body=lambda _url: bytes_book)


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    Each field row becomes a layout row; the canonical column matches the library convention.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return InstrumentsLayoutMetaReader().read()


def test_read_parses_layout_rows_with_canonical_names_and_provenance_with_campo(
    df_out: pd.DataFrame,
) -> None:
    """Read parses layout rows with canonical names and provenance with campo."""
    assert list(df_out["CAMPO"]) == ["ReportDate", "TickerSymbol", "CFICode"]


def test_read_parses_layout_rows_with_canonical_names_and_with_canonical_column(
    df_out: pd.DataFrame,
) -> None:
    """Read parses layout rows with canonical names and with canonical column."""
    assert list(df_out["CANONICAL_COLUMN"]) == ["RPT_DT", "TCKR_SYMB", "CFICD"]


def test_read_parses_layout_rows_with_canonical_names_and_provenance_with_coluna(
    df_out: pd.DataFrame,
) -> None:
    """Read parses layout rows with canonical names and provenance with coluna."""
    assert list(df_out["COLUNA"]) == [1, 2, 16]


def test_read_parses_layout_rows_with_canonical_names_and_with_campo_no_bvbg_028(
    df_out: pd.DataFrame,
) -> None:
    """Read parses layout rows with canonical names and with campo no bvbg 028."""
    assert list(df_out["CAMPO_NO_BVBG_028"]) == ["<RptParams>", "<EqtyInf>", "<EqtyInf>"]


def test_read_parses_layout_rows_with_canonical_names_and_stamps_the_source_key(
    df_out: pd.DataFrame,
) -> None:
    """Read parses layout rows with canonical names and stamps the source key."""
    assert (df_out["source_key"] == "instruments_layout_meta").all()


def test_read_parses_layout_rows_with_canonical_names_and_with_content_hash(
    df_out: pd.DataFrame,
) -> None:
    """Read parses layout rows with canonical names and with content hash."""
    assert "content_hash" in df_out.columns


@pytest.mark.usefixtures("_patch_download")
def test_canonical_columns_cover_the_instruments_contract() -> None:
    """Every canonical name the reader derives is a real UPPER_SNAKE column (no empty/NaN)."""
    df_out = InstrumentsLayoutMetaReader().read()

    assert all(str_col.isupper() and str_col for str_col in df_out["CANONICAL_COLUMN"])
