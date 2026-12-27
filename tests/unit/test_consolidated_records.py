"""Unit tests for the BDI consolidated trades reader (``ConsolidatedRecords``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked offline, against rows excerpted from a live response (session 2026-12-04). The
excerpt keeps both kinds of row B3 mixes in one session: rows whose ``Maximum`` lost its decimal
point (10^8 times too large, ISIN ``"-"``) and rows that are right (CFF and CRI with a real ISIN,
a trade count and an oscillation, from 2026-12-03). It also keeps a later settlement date and
whole-number prices sent as integers.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_CONSOLIDATED_RECORDS
from opendata_b3.daily_bulletin import BdiConsolidatedRecordsReader
from opendata_b3.daily_bulletin.consolidated_records import correct_maximum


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
_TS3 = "2026-12-03T00:00:00"
_ROW_RIGHT_CFF = [
    _TS3, _TS3, "0286626S35", "CFF", "BREMLPCTF0Y5",
    "EMPRESARIAL FUNDO DE INVESTIMENTO EM DIREITOS CREDITORIOS MULTISEGMENTOS",
    _TS3, 4, 111403.85, 111441.36366159, 111478.852085, 111478.852085, 111441.36366159, 2,
    445765.4, "-", 0.06,
]  # fmt: skip
_ROW_RIGHT_CRI = [
    _TS3, _TS3, "12E0025287", "CRI", "BRRBCSCRI2Q2", "OPEA SECURITIZADORA S/A",
    _TS3, 50, 724.708899, 724.708899, 724.708899, 724.708899, 724.708899, 2, 36235.44,
    "INTRAGRUPO", 19.07,
]  # fmt: skip
_PAGES = {
    1: [_ROW_ZERO_QTY, _ROW_INTRA, _ROW_EXTRA],
    2: [_ROW_FORWARD, _ROW_INTEGER_PRICE, _ROW_RIGHT_CFF, _ROW_RIGHT_CRI],
}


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
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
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


@pytest.mark.usefixtures("_patch_download")
def test_read_concatenates_every_page_without_repeating_a_row() -> None:
    """All pages are read and every glossary grouping triple appears once."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert len(df_out) == 7
    assert not df_out.duplicated(["TCKR_SYMB", "SETTLEMENT_DT", "BUSINESS_CLASS"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    for str_col in BDI_CONSOLIDATED_RECORDS.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["NUMBER_OF_TRADES"].dtype) == "Int64"
    assert df_out["RPT_DT"].iloc[0] == _DATE
    assert df_out["TRADE_DATE"].iloc[0] == _DATE
    assert df_out["SETTLEMENT_DT"].iloc[3] == date(2026, 12, 7)


@pytest.mark.usefixtures("_patch_download")
def test_isin_trade_count_and_oscillation_are_present_on_right_rows() -> None:
    """Right rows carry a real ISIN, a trade count and an oscillation; the others do not."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    ser_cri = df_out[df_out["TCKR_SYMB"] == "12E0025287"].iloc[0]

    assert ser_cri["ISIN"] == "BRRBCSCRI2Q2"
    assert ser_cri["NUMBER_OF_TRADES"] == 2
    assert ser_cri["OSC"] == "19.07"
    assert df_out["NUMBER_OF_TRADES"].isna().sum() == 5


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    set_provenance = set(BDI_CONSOLIDATED_RECORDS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_source_cols -= {"MAXIMUM_RAW"}
    set_declared = (
        set(BdiConsolidatedRecordsReader.dict_dtypes)
        | set(BdiConsolidatedRecordsReader.list_date_cols)
        | set(BdiConsolidatedRecordsReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_prices_and_volume_keep_the_source_text_exactly() -> None:
    """Decimal columns equal the source's printed digits; integers stay exact too."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    ser_integer = df_out[df_out["TCKR_SYMB"] == "26I09928512"].iloc[0]

    assert ser_intra["MINIMUM"] == Decimal("1967.26542069")
    assert ser_intra["VOLUME"] == Decimal("7869.06168276")
    assert ser_integer["MINIMUM"] == Decimal(340000)
    assert all(isinstance(obj_v, Decimal) for obj_v in df_out["VOLUME"])


@pytest.mark.usefixtures("_patch_download")
def test_scaled_row_is_divided_by_1e8_and_raw_is_kept() -> None:
    """A row whose maximum lost its decimal point is corrected exactly; the sent value stays."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    ser_integer = df_out[df_out["TCKR_SYMB"] == "26I09928512"].iloc[0]

    assert ser_intra["MAXIMUM"] == Decimal("1967.26542069")
    assert ser_intra["MAXIMUM_RAW"] == Decimal("196726542069")
    assert ser_integer["MAXIMUM"] == Decimal(340000)


@pytest.mark.usefixtures("_patch_download")
def test_right_row_passes_through_unchanged() -> None:
    """CFF and CRI rows are right in the source: maximum equals raw."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    ser_cff = df_out[df_out["TCKR_SYMB"] == "0286626S35"].iloc[0]
    ser_cri = df_out[df_out["TCKR_SYMB"] == "12E0025287"].iloc[0]

    assert ser_cff["MAXIMUM"] == ser_cff["MAXIMUM_RAW"] == Decimal("111478.852085")
    assert ser_cri["MAXIMUM"] == ser_cri["MAXIMUM_RAW"] == Decimal("724.708899")


@pytest.mark.usefixtures("_patch_download")
def test_every_row_of_the_excerpt_closes_and_none_is_null() -> None:
    """``MINIMUM <= AVERAGE <= MAXIMUM`` holds on every corrected row of the excerpt."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert df_out["MAXIMUM"].notna().all()
    assert all(
        dec_min <= dec_max and dec_avg <= dec_max + Decimal("0.000001")
        for dec_min, dec_avg, dec_max in zip(
            df_out["MINIMUM"], df_out["AVERAGE"], df_out["MAXIMUM"], strict=True
        )
    )
    assert df_out.columns.get_loc("MAXIMUM_RAW") + 1 == df_out.columns.get_loc("MAXIMUM")


def test_correct_maximum_keeps_a_right_integer_row() -> None:
    """A right row with whole-number prices is not scaled (``5 / 10^8`` is below the minimum)."""
    assert correct_maximum(Decimal(5), dec_avg=Decimal(5), dec_max=Decimal(5)) == Decimal(5)


def test_correct_maximum_is_null_when_the_row_does_not_close() -> None:
    """An average above the corrected maximum, or a maximum below the minimum, gives null."""
    assert correct_maximum(Decimal(10), dec_avg=Decimal(12), dec_max=Decimal(11)) is None
    assert correct_maximum(Decimal(10), dec_avg=Decimal(10), dec_max=Decimal(9)) is None
    assert correct_maximum(Decimal(10), dec_avg=Decimal(9), dec_max=Decimal(11)) is None


def test_correct_maximum_tolerates_a_rounded_average() -> None:
    """The average of a scaled row has 6 decimals, so it may exceed the maximum by 1e-6."""
    dec_out = correct_maximum(
        Decimal("1.1"), dec_avg=Decimal("1.100001"), dec_max=Decimal("110000000")
    )

    assert dec_out == Decimal("1.1")


@pytest.mark.parametrize(
    ("dec_min", "dec_avg", "dec_max"),
    [
        (None, Decimal(1), Decimal(1)),
        (Decimal(1), None, Decimal(1)),
        (Decimal(1), Decimal(1), None),
        (Decimal(0), Decimal(1), Decimal(1)),
        (Decimal(1), Decimal(-1), Decimal(1)),
        (Decimal(1), Decimal(1), Decimal(0)),
    ],
)
def test_correct_maximum_is_null_for_missing_zero_or_negative_inputs(
    dec_min: Decimal | None, *, dec_avg: Decimal | None, dec_max: Decimal | None
) -> None:
    """A missing, zero or negative input leaves the maximum null."""
    assert correct_maximum(dec_min, dec_avg=dec_avg, dec_max=dec_max) is None


@pytest.mark.usefixtures("_patch_download")
def test_read_nulls_maximum_but_keeps_raw_when_the_row_does_not_close(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """End to end: a non-closing row and a row sent without maximum get a null ``MAXIMUM``."""
    list_open = list(_ROW_RIGHT_CRI)
    list_open[_COLUMNS.index("Average")] = 900  # average above the maximum: does not close
    list_missing = list(_ROW_RIGHT_CFF)
    list_missing[_COLUMNS.index("Maximum")] = None
    monkeypatch.setitem(_PAGES, 1, [list_open, list_missing])
    monkeypatch.setitem(_PAGES, 2, [])

    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert df_out["MAXIMUM"].isna().all()
    assert df_out["MAXIMUM_RAW"].iloc[0] == Decimal("724.708899")
    assert pd.isna(df_out["MAXIMUM_RAW"].iloc[1])


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiConsolidatedRecordsReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_consolidated_records").all()
    assert "?sort=TckrSymb,SettlementDt,BusinessClass" in df_out["url"].iloc[0]


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert daily_bulletin.BdiConsolidatedRecordsReader is BdiConsolidatedRecordsReader
    assert "BdiConsolidatedRecordsReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiConsolidatedRecordsReader")
