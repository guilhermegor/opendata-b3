"""Unit tests for the BDI instrument registration reader.

The fixture rows are excerpts of **live** ``InstrumentRegistration`` responses (sessions
2026-11-12, 2026-11-17 and 2026-12-07, queried 2026-12-08), irregularities kept: every row carries
one more position than the header names (always ``null``), the serial number is zero-padded text
(``0160``), whole numbers arrive where decimals are usual, and some maturities sit in the year
2999.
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
from opendata_b3._internal.config.contracts import BDI_INSTRUMENT_REGISTRATION
from opendata_b3.daily_bulletin import BdiInstrumentRegistrationReader


_DATE = date(2026, 12, 7)
# The header exactly as the API sends it (18 names); the rows below carry 19 positions.
_COLUMNS = [
    "DtRef",
    "TckrSymb",
    "ISIN",
    "Issuer",
    "InstrumentType",
    "Encouraged",
    "SerialNumber",
    "IssueNumber",
    "Indexer",
    "IndexerPercentage",
    "AdditionalFee",
    "CalculationBasis",
    "Maturity",
    "QuantityIssued",
    "UnitPrice",
    "Effort",
    "IssueType",
    "Offert",
]
_PAGE_ONE = [
    # COE: no ISIN, no issue number, no indexer percentage, spread or day count.
    [
        "2026-12-07T00:00:00",
        "IT0125IHTHM",
        None,
        "ITAU UNIBANCO S.A.",
        "COE",
        "False",
        "0",
        None,
        "SEM REMUNERACAO",
        None,
        None,
        None,
        "2030-09-16T00:00:00",
        100000,
        1,
        "False",
        "PUBLICA",
        "-",
        None,
    ],
    # CFF: fractional quantity and unit price; serial number "1".
    [
        "2026-11-12T00:00:00",
        "0230905SAL",
        None,
        "FUNDO DE INVESTIMENTO FINANCEIRO MULTIMERCADO CREDITO PRIVADO SALUS",
        "CFF",
        "False",
        "1",
        1,
        "Sem Indice",
        None,
        None,
        None,
        "2050-05-30T00:00:00",
        15251598.3271,
        22013280.06,
        "False",
        "PUBLICA",
        "-",
        None,
    ],
    # CRI: zero-padded serial "0160", a spread with decimals and a day count.
    [
        "2026-11-12T00:00:00",
        "11E0014083",
        None,
        "RIZA II SECURITIZADORA S.A.",
        "CRI",
        "False",
        "0160",
        2,
        "TR",
        None,
        9.8,
        360,
        "2030-09-10T00:00:00",
        299,
        334448.16,
        "True",
        "PUBLICA",
        "-",
        None,
    ],
    # CRI: a whole indexer percentage and a six-decimal unit price.
    [
        "2026-11-12T00:00:00",
        "13I0049561",
        "BRTSSACRI4V9",
        "TRAVESSIA SECURITIZADORA S.A.",
        "CRI",
        "False",
        "1",
        68,
        "DI",
        96,
        None,
        252,
        "2030-08-10T00:00:00",
        223423,
        1521.777708,
        "True",
        "PUBLICA",
        "-",
        None,
    ],
]
_PAGE_TWO = [
    # CDCA: a fractional indexer percentage.
    [
        "2026-11-17T00:00:00",
        "24G02736840",
        "BREGHTCDC037",
        "BTG PACTUAL COMMODITIES SERTRADING SA",
        "CDCA",
        "False",
        "0",
        None,
        "DI",
        102.5,
        None,
        252,
        "2031-07-15T00:00:00",
        288822,
        1000,
        "False",
        "PUBLICA",
        "AUTOMATICO",
        None,
    ],
    # CFF: a maturity far beyond pandas' timestamp range, a private issue and the incentive flag.
    [
        "2026-11-12T00:00:00",
        "111260901P",
        None,
        "PRIME PORTFOLIO FUNDO DE INVESTIMENTO IMOBILIARIO RESPONSABILIDADE LIMITADA",
        "CFF",
        "True",
        "1",
        1,
        "Sem Indice",
        None,
        None,
        None,
        "2999-01-23T00:00:00",
        5000,
        500000,
        "False",
        "PRIVADA",
        "-",
        None,
    ],
]


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_pages: dict[int, list[list[object]]],
) -> list[str]:
    """Serve ``dict_pages`` by page number and an empty page after them.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    dict_pages : dict of {int: list of list of object}
        Positional rows of each page, keyed by the 1-indexed page number.

    Returns
    -------
    list of str
        The URLs requested, in order, filled as the reader runs.
    """
    list_urls: list[str] = []

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        list_urls.append(str_url)
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": dict_pages.get(int_page, []),
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    return list_urls


@pytest.fixture
def patch_download(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Serve the excerpt rows as two pages.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    list of str
        The URLs requested, in order.
    """
    return _install_download(monkeypatch, dict_pages={1: _PAGE_ONE, 2: _PAGE_TWO})


def test_reader_is_paginated_and_sorted_by_the_unique_ticker() -> None:
    """The table spans many pages and B3 does not sort it, so the URL asks for the ticker."""
    str_url = BdiInstrumentRegistrationReader(_DATE).build_url(2)

    assert str_url.endswith("/InstrumentRegistration/2026-12-07/2026-12-07/2/1000?sort=TckrSymb")
    assert BdiInstrumentRegistrationReader.int_max_pages is None


def test_read_follows_the_pages_until_the_first_empty_one(patch_download: list[str]) -> None:
    """Two pages of rows are joined, and the empty third page ends the read."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read()

    assert len(df_out) == 6
    assert [str_url.split("?")[0].rsplit("/", 2)[1] for str_url in patch_download] == [
        "1",
        "2",
        "3",
    ]


@pytest.mark.usefixtures("patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The 18 source columns arrive typed as declared, in the source order."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read()

    assert list(df_out.columns[:18]) == list(BDI_INSTRUMENT_REGISTRATION.tuple_required)
    assert df_out["DT_REF"].iloc[0] == date(2026, 12, 7)
    assert df_out["MATURITY"].iloc[0] == date(2030, 9, 16)
    assert str(df_out["ISSUE_NUMBER"].dtype) == "Int64"
    assert str(df_out["CALCULATION_BASIS"].dtype) == "Int64"
    for str_col in ("INDEXER_PERCENTAGE", "ADDITIONAL_FEE", "QUANTITY_ISSUED", "UNIT_PRICE"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.mark.usefixtures("patch_download")
def test_the_unnamed_nineteenth_position_is_dropped() -> None:
    """Rows are one position wider than the header; the always-null tail adds no column."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read()
    set_provenance = set(BDI_INSTRUMENT_REGISTRATION.PROVENANCE_COLUMNS)

    assert {s for s in df_out.columns if s not in set_provenance} == set(
        BDI_INSTRUMENT_REGISTRATION.tuple_required
    )


@pytest.mark.usefixtures("patch_download")
def test_values_are_exact_not_approximate() -> None:
    """Decimals equal the source text, whole numbers included."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["0230905SAL", "QUANTITY_ISSUED"] == Decimal("15251598.3271")
    assert df_out.loc["0230905SAL", "UNIT_PRICE"] == Decimal("22013280.06")
    assert df_out.loc["13I0049561", "UNIT_PRICE"] == Decimal("1521.777708")
    assert df_out.loc["13I0049561", "INDEXER_PERCENTAGE"] == Decimal("96")
    assert df_out.loc["24G02736840", "INDEXER_PERCENTAGE"] == Decimal("102.5")
    assert df_out.loc["11E0014083", "ADDITIONAL_FEE"] == Decimal("9.8")
    assert df_out.loc["IT0125IHTHM", "UNIT_PRICE"] == Decimal("1")


@pytest.mark.usefixtures("patch_download")
def test_missing_values_stay_missing() -> None:
    """A COE has no ISIN, issue number, percentage, spread or day count: all stay missing."""
    ser_row = BdiInstrumentRegistrationReader(_DATE).read().iloc[0]

    assert ser_row["TCKR_SYMB"] == "IT0125IHTHM"
    for str_col in (
        "ISIN",
        "ISSUE_NUMBER",
        "INDEXER_PERCENTAGE",
        "ADDITIONAL_FEE",
        "CALCULATION_BASIS",
    ):
        assert pd.isna(ser_row[str_col]), str_col
    assert ser_row["INDEXER"] == "SEM REMUNERACAO"


@pytest.mark.usefixtures("patch_download")
def test_the_serial_number_keeps_its_leading_zero() -> None:
    """``0160`` would become ``160`` as a number, merging two different series."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["11E0014083", "SERIAL_NUMBER"] == "0160"
    assert df_out.loc["IT0125IHTHM", "SERIAL_NUMBER"] == "0"


@pytest.mark.usefixtures("patch_download")
def test_a_far_future_maturity_is_a_real_date() -> None:
    """A maturity in 2999 overflows pandas timestamps and must still come out as a date."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["111260901P", "MATURITY"] == date(2999, 1, 23)
    assert df_out.loc["IT0125IHTHM", "MATURITY"] == date(2030, 9, 16)


@pytest.mark.usefixtures("patch_download")
def test_flags_and_offer_columns_keep_the_source_text() -> None:
    """The true/false flags, the issue type and the offer indicator arrive as sent."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["111260901P", "ENCOURAGED"] == "True"
    assert df_out.loc["IT0125IHTHM", "ENCOURAGED"] == "False"
    assert df_out.loc["11E0014083", "EFFORT"] == "True"
    assert df_out.loc["111260901P", "ISSUE_TYPE"] == "PRIVADA"
    assert df_out.loc["24G02736840", "OFFERT"] == "AUTOMATICO"
    assert df_out.loc["IT0125IHTHM", "OFFERT"] == "-"


@pytest.mark.usefixtures("patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read()
    set_provenance = set(BDI_INSTRUMENT_REGISTRATION.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiInstrumentRegistrationReader.dict_dtypes)
        | set(BdiInstrumentRegistrationReader.list_date_cols)
        | set(BdiInstrumentRegistrationReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday, or a session B3 did not publish, returns no rows and honours the contract."""
    _install_download(monkeypatch, dict_pages={})

    df_out = BdiInstrumentRegistrationReader(date(2026, 12, 4)).read()

    assert df_out.empty
    assert list(df_out.columns[:18]) == list(BDI_INSTRUMENT_REGISTRATION.tuple_required)


@pytest.mark.usefixtures("patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the first page's URL."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_instrument_registration").all()
    assert (
        df_out["url"]
        .iloc[0]
        .endswith("/InstrumentRegistration/2026-12-07/2026-12-07/1/1000?sort=TckrSymb")
    )


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiInstrumentRegistrationReader is BdiInstrumentRegistrationReader
    assert "BdiInstrumentRegistrationReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiInstrumentRegistrationReader")
