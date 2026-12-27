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


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiConsolidatedRecordsReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's ConsolidatedRecords table for the requested session."""
    str_url = BdiConsolidatedRecordsReader(_DATE).build_url(1)
    assert "/ConsolidatedRecords/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's ConsolidatedRecords table for the requested session."""
    str_url = BdiConsolidatedRecordsReader(_DATE).build_url(1)
    assert "/2026-12-04/2026-12-04/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The endpoint spans hundreds of pages, so the read must run until exhaustion."""
    assert BdiConsolidatedRecordsReader.int_max_pages is None


def test_reader_is_sorted_by_a_row_unique_key() -> None:
    """Without this sort B3 repeats and loses rows across pages (207 531 of 229 810 distinct)."""
    str_sort = "TckrSymb,SettlementDt,BusinessClass"
    assert BdiConsolidatedRecordsReader.str_sort == str_sort


def test_page_url_carries_the_sort() -> None:
    """Without this sort B3 repeats and loses rows across pages (207 531 of 229 810 distinct)."""
    str_sort = "TckrSymb,SettlementDt,BusinessClass"
    assert BdiConsolidatedRecordsReader(_DATE).build_url(2).endswith(f"/2/1000?sort={str_sort}")


def test_contract_pins_seventeen_columns() -> None:
    """Sixteen glossary terms plus the hidden report date, in the source's order."""
    assert len(BDI_CONSOLIDATED_RECORDS.tuple_required) == 17


def test_contract_starts_with_the_report_date() -> None:
    """Sixteen glossary terms plus the hidden report date, in the source's order."""
    assert BDI_CONSOLIDATED_RECORDS.tuple_required[0] == "RPT_DT"


def test_contract_is_full_column() -> None:
    """Sixteen glossary terms plus the hidden report date, in the source's order."""
    assert BDI_CONSOLIDATED_RECORDS.bool_full_column


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """All pages are read and every glossary grouping triple appears once."""
    assert len(df_out) == 7


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """All pages are read and every glossary grouping triple appears once."""
    assert not df_out.duplicated(["TCKR_SYMB", "SETTLEMENT_DT", "BUSINESS_CLASS"]).any()


@pytest.mark.parametrize("str_col", BDI_CONSOLIDATED_RECORDS.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_number_of_trades_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert str(df_out["NUMBER_OF_TRADES"].dtype) == "Int64"


def test_read_keeps_the_rpt_dt_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert df_out["RPT_DT"].iloc[0] == _DATE


def test_read_keeps_the_trade_date_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert df_out["TRADE_DATE"].iloc[0] == _DATE


def test_read_keeps_the_settlement_dt_value_of_row_3(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert df_out["SETTLEMENT_DT"].iloc[3] == date(2026, 12, 7)


def test_right_row_keeps_its_isin(df_out: pd.DataFrame) -> None:
    """Right rows carry a real ISIN, a trade count and an oscillation; the others do not."""
    ser_cri = df_out[df_out["TCKR_SYMB"] == "12E0025287"].iloc[0]
    assert ser_cri["ISIN"] == "BRRBCSCRI2Q2"


def test_right_row_keeps_its_trade_count(df_out: pd.DataFrame) -> None:
    """Right rows carry a real ISIN, a trade count and an oscillation; the others do not."""
    ser_cri = df_out[df_out["TCKR_SYMB"] == "12E0025287"].iloc[0]
    assert ser_cri["NUMBER_OF_TRADES"] == 2


def test_right_row_keeps_its_oscillation(df_out: pd.DataFrame) -> None:
    """Right rows carry a real ISIN, a trade count and an oscillation; the others do not."""
    ser_cri = df_out[df_out["TCKR_SYMB"] == "12E0025287"].iloc[0]
    assert ser_cri["OSC"] == "19.07"


def test_trade_count_is_missing_on_the_other_rows(df_out: pd.DataFrame) -> None:
    """Right rows carry a real ISIN, a trade count and an oscillation; the others do not."""
    assert df_out["NUMBER_OF_TRADES"].isna().sum() == 5


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_CONSOLIDATED_RECORDS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_source_cols -= {"MAXIMUM_RAW"}
    set_declared = (
        set(BdiConsolidatedRecordsReader.dict_dtypes)
        | set(BdiConsolidatedRecordsReader.list_date_cols)
        | set(BdiConsolidatedRecordsReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_minimum_price_keeps_every_source_digit(df_out: pd.DataFrame) -> None:
    """Decimal columns equal the source's printed digits; integers stay exact too."""
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    assert ser_intra["MINIMUM"] == Decimal("1967.26542069")


def test_volume_keeps_every_source_digit(df_out: pd.DataFrame) -> None:
    """Decimal columns equal the source's printed digits; integers stay exact too."""
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    assert ser_intra["VOLUME"] == Decimal("7869.06168276")


def test_integer_price_is_exact(df_out: pd.DataFrame) -> None:
    """Decimal columns equal the source's printed digits; integers stay exact too."""
    ser_integer = df_out[df_out["TCKR_SYMB"] == "26I09928512"].iloc[0]
    assert ser_integer["MINIMUM"] == Decimal(340000)


def test_read_returns_volume_as_decimals(df_out: pd.DataFrame) -> None:
    """Decimal columns equal the source's printed digits; integers stay exact too."""
    assert all(isinstance(obj_v, Decimal) for obj_v in df_out["VOLUME"])


def test_scaled_maximum_is_divided_by_1e8(df_out: pd.DataFrame) -> None:
    """A row whose maximum lost its decimal point is corrected exactly; the sent value stays."""
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    assert ser_intra["MAXIMUM"] == Decimal("1967.26542069")


def test_scaled_maximum_keeps_the_raw_value(df_out: pd.DataFrame) -> None:
    """A row whose maximum lost its decimal point is corrected exactly; the sent value stays."""
    ser_intra = df_out[df_out["TCKR_SYMB"] == "CDB1201SKRD"].iloc[0]
    assert ser_intra["MAXIMUM_RAW"] == Decimal("196726542069")


def test_scaled_integer_maximum_is_divided_by_1e8(df_out: pd.DataFrame) -> None:
    """A row whose maximum lost its decimal point is corrected exactly; the sent value stays."""
    ser_integer = df_out[df_out["TCKR_SYMB"] == "26I09928512"].iloc[0]
    assert ser_integer["MAXIMUM"] == Decimal(340000)


def test_cff_right_row_maximum_is_unchanged(df_out: pd.DataFrame) -> None:
    """CFF and CRI rows are right in the source: maximum equals raw."""
    ser_cff = df_out[df_out["TCKR_SYMB"] == "0286626S35"].iloc[0]
    assert ser_cff["MAXIMUM"] == ser_cff["MAXIMUM_RAW"] == Decimal("111478.852085")


def test_cri_right_row_maximum_is_unchanged(df_out: pd.DataFrame) -> None:
    """CFF and CRI rows are right in the source: maximum equals raw."""
    ser_cri = df_out[df_out["TCKR_SYMB"] == "12E0025287"].iloc[0]
    assert ser_cri["MAXIMUM"] == ser_cri["MAXIMUM_RAW"] == Decimal("724.708899")


def test_no_maximum_is_missing(df_out: pd.DataFrame) -> None:
    """``MINIMUM <= AVERAGE <= MAXIMUM`` holds on every corrected row of the excerpt."""
    assert df_out["MAXIMUM"].notna().all()


def test_every_row_closes_between_minimum_average_and_maximum(df_out: pd.DataFrame) -> None:
    """``MINIMUM <= AVERAGE <= MAXIMUM`` holds on every corrected row of the excerpt."""
    assert all(
        dec_min <= dec_max and dec_avg <= dec_max + Decimal("0.000001")
        for dec_min, dec_avg, dec_max in zip(
            df_out["MINIMUM"], df_out["AVERAGE"], df_out["MAXIMUM"], strict=True
        )
    )


def test_raw_maximum_sits_beside_the_corrected_one(df_out: pd.DataFrame) -> None:
    """``MINIMUM <= AVERAGE <= MAXIMUM`` holds on every corrected row of the excerpt."""
    assert df_out.columns.get_loc("MAXIMUM_RAW") + 1 == df_out.columns.get_loc("MAXIMUM")


def test_correct_maximum_keeps_a_right_integer_row() -> None:
    """A right row with whole-number prices is not scaled (``5 / 10^8`` is below the minimum)."""
    assert correct_maximum(Decimal(5), dec_avg=Decimal(5), dec_max=Decimal(5)) == Decimal(5)


def test_correct_maximum_is_null_when_the_average_exceeds_it() -> None:
    """An average above the corrected maximum, or a maximum below the minimum, gives null."""
    assert correct_maximum(Decimal(10), dec_avg=Decimal(12), dec_max=Decimal(11)) is None


def test_correct_maximum_is_null_when_it_is_below_the_minimum() -> None:
    """An average above the corrected maximum, or a maximum below the minimum, gives null."""
    assert correct_maximum(Decimal(10), dec_avg=Decimal(10), dec_max=Decimal(9)) is None


def test_correct_maximum_is_null_when_the_minimum_exceeds_the_average() -> None:
    """An average above the corrected maximum, or a maximum below the minimum, gives null."""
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
def test_read_leaves_maximum_all_null(monkeypatch: pytest.MonkeyPatch) -> None:
    """End to end: a non-closing row and a row sent without maximum get a null ``MAXIMUM``."""
    list_open = list(_ROW_RIGHT_CRI)
    list_open[_COLUMNS.index("Average")] = 900  # average above the maximum: does not close
    list_missing = list(_ROW_RIGHT_CFF)
    list_missing[_COLUMNS.index("Maximum")] = None
    monkeypatch.setitem(_PAGES, 1, [list_open, list_missing])
    monkeypatch.setitem(_PAGES, 2, [])
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    assert df_out["MAXIMUM"].isna().all()


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_maximum_raw_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """End to end: a non-closing row and a row sent without maximum get a null ``MAXIMUM``."""
    list_open = list(_ROW_RIGHT_CRI)
    list_open[_COLUMNS.index("Average")] = 900  # average above the maximum: does not close
    list_missing = list(_ROW_RIGHT_CFF)
    list_missing[_COLUMNS.index("Maximum")] = None
    monkeypatch.setitem(_PAGES, 1, [list_open, list_missing])
    monkeypatch.setitem(_PAGES, 2, [])
    df_out = BdiConsolidatedRecordsReader(_DATE).read()
    assert df_out["MAXIMUM_RAW"].iloc[0] == Decimal("724.708899")


@pytest.mark.usefixtures("_patch_download")
def test_the_raw_maximum_stays_missing_when_the_source_sends_none(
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
    assert pd.isna(df_out["MAXIMUM_RAW"].iloc[1])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_consolidated_records").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert "?sort=TckrSymb,SettlementDt,BusinessClass" in df_out["url"].iloc[0]


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert daily_bulletin.BdiConsolidatedRecordsReader is BdiConsolidatedRecordsReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiConsolidatedRecordsReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiConsolidatedRecordsReader")
