"""Unit tests for the BDI consolidated trades reader (``ConsolidatedRecords``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked offline, against rows excerpted from a live response (session 2026-12-04). The
excerpt keeps the source's irregularities: ``Maximum`` is about 10^8 times ``Closing``,
``NumberOfTrades`` is ``null``, ``ISIN`` and ``Osc`` are the text ``"-"``, most rows have
``Quantity`` 0, one row settles on a later date, and whole-number prices arrive as integers.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import BDI_CONSOLIDATED_RECORDS
from opendata_b3.daily_bulletin import BdiConsolidatedRecordsReader


_DATE = date(2026, 12, 4)
_TS = "2026-12-04T00:00:00"
_COLUMNS = [
    "RptDt",
    "TradeDate",
    "TckrSymb",
    "InstrumentCode",
    "ISIN",
    "Issuer",
    "SettlementDt",
    "Quantity",
    "Minimum",
    "Average",
    "Maximum",
    "Closing",
    "ReferencePrice",
    "NumberOfTrades",
    "Volume",
    "BusinessClass",
    "Osc",
]
_ROW_ZERO_QTY = [
    _TS, _TS, "23G04211646", "CCB", "-",
    "STELLANTIS FINANCIAMENTOS SOCIEDADE DE CREDITO FINANCIAMENTO E INVESTIMENTO S.A.",
    _TS, 0, 19815.8, 19815.8, 1981580000000, 19815.8, 19815.8, None, 19815.8, "-", "-",
]  # fmt: skip
_ROW_INTRA = [
    _TS, _TS, "CDB1201SKRD", "CDB", "-", "BANCO PINE S/A",
    _TS, 4, 1967.26542069, 1967.265421, 196726542069, 1967.26542069, 1967.265421, None,
    7869.06168276, "INTRAGRUPO", "-",
]  # fmt: skip
_ROW_EXTRA = [
    _TS, _TS, "CDB123D133B", "CDB", "-", "BANCO C6 CONSIGNADO S.A",
    _TS, 49, 1714.541403, 1714.541403, 171454140300, 1714.541403, 1714.541403, None,
    84012.528747, "EXTRAGRUPO", "-",
]  # fmt: skip
_ROW_FORWARD = [
    _TS, _TS, "CDB424CB9QT", "CDB", "-", "BANCO BTG PACTUAL S.A.",
    "2026-12-07T00:00:00", 7, 1.142918, 1.142918, 114291800, 1.142918, 1.142918, None,
    8.000426, "INTRAGRUPO", "-",
]  # fmt: skip
_ROW_INTEGER_PRICE = [
    _TS, _TS, "26I09928512", "CCI", "-", "GALLERIA FINANCAS SECURITIZADORA SA.",
    _TS, 0, 340000, 340000, 34000000000000, 340000, 340000, None, 340000, "-", "-",
]  # fmt: skip
_PAGES = {1: [_ROW_ZERO_QTY, _ROW_INTRA, _ROW_EXTRA], 2: [_ROW_FORWARD, _ROW_INTEGER_PRICE]}


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as two pages and then an empty one, like the live endpoint.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """

    def _fake_download(
        str_url: str,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.split("?")[0].rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": _PAGES.get(int_page, []),
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def test_reader_targets_the_consolidated_records_endpoint() -> None:
    """The URL names B3's ConsolidatedRecords table for the requested session."""
    str_url = BdiConsolidatedRecordsReader(_DATE).build_url(1)

    assert "/ConsolidatedRecords/" in str_url
    assert "/2026-12-04/2026-12-04/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The endpoint spans hundreds of pages, so the read must run until exhaustion."""
    assert BdiConsolidatedRecordsReader.int_max_pages is None


def test_reader_asks_b3_for_the_row_unique_sort() -> None:
    """Without this sort B3 repeats and loses rows across pages (207 531 of 229 810 distinct)."""
    str_sort = "TckrSymb,SettlementDt,BusinessClass"

    assert BdiConsolidatedRecordsReader.str_sort == str_sort
    assert BdiConsolidatedRecordsReader(_DATE).build_url(2).endswith(f"/2/1000?sort={str_sort}")


def test_contract_pins_the_seventeen_source_columns() -> None:
    """Sixteen glossary terms plus the hidden report date, in the source's order."""
    assert len(BDI_CONSOLIDATED_RECORDS.tuple_required) == 17
    assert BDI_CONSOLIDATED_RECORDS.tuple_required[0] == "RPT_DT"
    assert BDI_CONSOLIDATED_RECORDS.bool_full_column


def test_read_concatenates_every_page_without_repeating_a_row(_patch_download: None) -> None:
    """All pages are read and every glossary grouping triple appears once."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert len(df_out) == 5
    assert not df_out.duplicated(["TCKR_SYMB", "SETTLEMENT_DT", "BUSINESS_CLASS"]).any()


def test_read_returns_the_contract_columns_typed(_patch_download: None) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    for str_col in BDI_CONSOLIDATED_RECORDS.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["NUMBER_OF_TRADES"].dtype) == "Int64"
    assert df_out["RPT_DT"].iloc[0] == _DATE
    assert df_out["TRADE_DATE"].iloc[0] == _DATE
    assert df_out["SETTLEMENT_DT"].iloc[3] == date(2026, 12, 7)


def test_source_columns_that_are_entirely_empty_are_justified(_patch_download: None) -> None:
    """``NUMBER_OF_TRADES`` is null and ``ISIN`` / ``OSC`` are ``"-"`` on every row."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert df_out["NUMBER_OF_TRADES"].isna().all()
    assert (df_out["ISIN"] == "-").all()
    assert (df_out["OSC"] == "-").all()


def test_every_source_column_is_explicitly_typed(_patch_download: None) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    set_provenance = set(BDI_CONSOLIDATED_RECORDS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiConsolidatedRecordsReader.dict_dtypes)
        | set(BdiConsolidatedRecordsReader.list_date_cols)
        | set(BdiConsolidatedRecordsReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


def test_prices_and_volume_keep_the_source_text_exactly(_patch_download: None) -> None:
    """Decimal columns equal the source's printed digits; integers stay exact too."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    ser_integer = df_out[df_out["TCKR_SYMB"] == "26I09928512"].iloc[0]

    assert ser_intra["MINIMUM"] == Decimal("1967.26542069")
    assert ser_intra["VOLUME"] == Decimal("7869.06168276")
    assert ser_intra["MAXIMUM"] == Decimal("196726542069")
    assert ser_integer["MINIMUM"] == Decimal(340000)
    assert all(isinstance(obj_v, Decimal) for obj_v in df_out["VOLUME"])


def test_maximum_is_kept_as_the_source_sends_it(_patch_download: None) -> None:
    """``MAXIMUM`` is 10^8 times ``CLOSING`` in the source; the reader does not rescale it."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert (df_out["MAXIMUM"] == df_out["CLOSING"] * Decimal(10) ** 8).all()


def test_read_stamps_this_readers_source_key(_patch_download: None) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_consolidated_records").all()
    assert "?sort=TckrSymb,SettlementDt,BusinessClass" in df_out["url"].iloc[0]


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiConsolidatedRecordsReader is BdiConsolidatedRecordsReader
    assert "BdiConsolidatedRecordsReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiConsolidatedRecordsReader")
