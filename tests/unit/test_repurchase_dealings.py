"""Unit tests for the BDI repurchase dealings reader (``RepurchaseDealings``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows excerpted from
a live response (session 2026-11-11). The excerpt keeps the source's irregularities: the money
columns mix integers (``12000000``) with decimals (``521129.88``), and ``TckrSymb`` holds an
instrument type code, not a ticker.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import BDI_REPURCHASE_DEALINGS
from opendata_b3.daily_bulletin import BdiRepurchaseDealingsReader


_DATE = date(2026, 11, 11)
_TS = "2026-11-11T00:00:00"
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "AverageTerm",
    "AverageFinancial",
    "NumberOfDealings",
    "FinancialValue",
]
_ROWS = [
    [_TS, "CPR", 37, 12000000, 2, 24000000],
    [_TS, "CRA", 69, 521129.88, 537, 279846744.34],
    [_TS, "LCI", 61, 1243000, 1, 1243000],
    [_TS, "NC", 330, 3433442.23, 3, 10300326.69],
]


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as one page and then an empty one, like the live endpoint.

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
        int_page = int(str_url.rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": _ROWS if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_reader_targets_the_repurchase_dealings_endpoint() -> None:
    """The URL names B3's RepurchaseDealings table for the requested session."""
    str_url = BdiRepurchaseDealingsReader(_DATE).build_url(1)

    assert "/RepurchaseDealings/" in str_url
    assert "/2026-11-11/2026-11-11/" in str_url


def test_reader_is_declared_single_page_and_unsorted() -> None:
    """A session holds at most ten rows, one per instrument type: one page, no sort."""
    assert BdiRepurchaseDealingsReader.int_max_pages == 1
    assert BdiRepurchaseDealingsReader.str_sort is None


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    df_out = BdiRepurchaseDealingsReader(_DATE).read()

    assert len(df_out) == 4
    for str_col in BDI_REPURCHASE_DEALINGS.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["AVERAGE_TERM"].dtype) == "Int64"
    assert str(df_out["NUMBER_OF_DEALINGS"].dtype) == "Int64"
    assert df_out["RPT_DT"].iloc[0] == _DATE


@pytest.mark.usefixtures("_patch_download")
def test_instrument_type_is_unique_per_session() -> None:
    """One row per instrument type and reference date."""
    df_out = BdiRepurchaseDealingsReader(_DATE).read()

    assert not df_out.duplicated(["RPT_DT", "TCKR_SYMB"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiRepurchaseDealingsReader(_DATE).read()
    set_provenance = set(BDI_REPURCHASE_DEALINGS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiRepurchaseDealingsReader.dict_dtypes)
        | set(BdiRepurchaseDealingsReader.list_date_cols)
        | set(BdiRepurchaseDealingsReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_money_keeps_the_source_text_exactly() -> None:
    """Average and total financial value equal the source's printed digits, as ``Decimal``.

    Integer-valued money (``12000000``) and decimal money (``521129.88``) are both exact.
    """
    df_out = BdiRepurchaseDealingsReader(_DATE).read()
    df_cra = df_out[df_out["TCKR_SYMB"] == "CRA"].iloc[0]

    assert df_cra["AVERAGE_FINANCIAL"] == Decimal("521129.88")
    assert df_cra["FINANCIAL_VALUE"] == Decimal("279846744.34")
    assert df_out["AVERAGE_FINANCIAL"].iloc[0] == Decimal("12000000")
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["FINANCIAL_VALUE"])
    assert sum(df_out["FINANCIAL_VALUE"]) == Decimal("315390071.03")


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiRepurchaseDealingsReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_repurchase_dealings").all()
    assert df_out["url"].iloc[0].endswith("/RepurchaseDealings/2026-11-11/2026-11-11/1/1000")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export no longer exists."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiRepurchaseDealingsReader is BdiRepurchaseDealingsReader
    assert "BdiRepurchaseDealingsReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiRepurchaseDealingsReader")
