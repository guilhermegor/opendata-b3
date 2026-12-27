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


@pytest.fixture
def str_url_reader_is_paginated_and_sorted_by() -> str:
    """Arrange the case below.

    The table spans many pages and B3 does not sort it, so the URL asks for the ticker.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiInstrumentRegistrationReader(_DATE).build_url(2)


def test_reader_is_paginated_and_sorted_ending_in_instrumentregistration_2026_12_07(
    str_url_reader_is_paginated_and_sorted_by: str,
) -> None:
    """Reader is paginated and sorted ending in instrumentregistration 2026 12 07."""
    str_url = str_url_reader_is_paginated_and_sorted_by

    assert str_url.endswith("/InstrumentRegistration/2026-12-07/2026-12-07/2/1000?sort=TckrSymb")


@pytest.mark.usefixtures("str_url_reader_is_paginated_and_sorted_by")
def test_reader_is_paginated_and_sorted_by_the_unique_ticker_with_max_pages_unset() -> None:
    """Reader is paginated and sorted by the unique ticker with max pages unset."""
    assert BdiInstrumentRegistrationReader.int_max_pages is None


@pytest.fixture
def df_out_read_follows_the_pages_until_the(patch_download: list[str]) -> pd.DataFrame:
    """Arrange this case: two pages of rows are joined, and the empty third page ends the read.

    Parameters
    ----------
    patch_download : list[str]
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiInstrumentRegistrationReader(_DATE).read()


def test_read_follows_the_pages_until_the_first_empty_one_with_6_rows(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read follows the pages until the first empty one with 6 rows."""
    df_out = df_out_read_follows_the_pages_until_the

    assert len(df_out) == 6


@pytest.mark.usefixtures("df_out_read_follows_the_pages_until_the")
def test_read_follows_the_pages_until_the_first_checking_str_url_split_0_rsplit(
    patch_download: list[str],
) -> None:
    """Read follows the pages until the first checking str url split 0 rsplit."""
    assert [str_url.split("?")[0].rsplit("/", 2)[1] for str_url in patch_download] == [
        "1",
        "2",
        "3",
    ]


def test_read_returns_the_contract_columns_in_order(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read returns the contract columns in order."""
    df_out = df_out_read_follows_the_pages_until_the

    assert list(df_out.columns[:18]) == list(BDI_INSTRUMENT_REGISTRATION.tuple_required)


def test_read_returns_the_typed_dt_ref_of_the_first_row(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read returns the typed dt ref of the first row."""
    df_out = df_out_read_follows_the_pages_until_the

    assert df_out["DT_REF"].iloc[0] == date(2026, 12, 7)


def test_read_returns_the_typed_maturity_of_the_first_row(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read returns the typed maturity of the first row."""
    df_out = df_out_read_follows_the_pages_until_the

    assert df_out["MATURITY"].iloc[0] == date(2030, 9, 16)


def test_read_types_issue_number(df_out_read_follows_the_pages_until_the: pd.DataFrame) -> None:
    """Read types issue number."""
    df_out = df_out_read_follows_the_pages_until_the

    assert str(df_out["ISSUE_NUMBER"].dtype) == "Int64"


def test_read_types_calculation_basis(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read types calculation basis."""
    df_out = df_out_read_follows_the_pages_until_the

    assert str(df_out["CALCULATION_BASIS"].dtype) == "Int64"


@pytest.mark.parametrize(
    "str_col", ["INDEXER_PERCENTAGE", "ADDITIONAL_FEE", "QUANTITY_ISSUED", "UNIT_PRICE"]
)
def test_read_returns_decimals_for_each_col(
    df_out_read_follows_the_pages_until_the: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns decimals for each col."""
    df_out = df_out_read_follows_the_pages_until_the

    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.mark.usefixtures("patch_download")
def test_the_unnamed_nineteenth_position_is_dropped() -> None:
    """Rows are one position wider than the header; the always-null tail adds no column."""
    df_out = BdiInstrumentRegistrationReader(_DATE).read()
    set_provenance = set(BDI_INSTRUMENT_REGISTRATION.PROVENANCE_COLUMNS)

    assert {s for s in df_out.columns if s not in set_provenance} == set(
        BDI_INSTRUMENT_REGISTRATION.tuple_required
    )


@pytest.fixture
def df_out_values_are_exact_not_approximate(patch_download: None) -> pd.DataFrame:
    """Arrange this case: decimals equal the source text, whole numbers included.

    Parameters
    ----------
    patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiInstrumentRegistrationReader(_DATE).read().set_index("TCKR_SYMB")


def test_values_are_exact_not_approximate_with_quantity_issued_in_0230905sal(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with quantity issued in 0230905sal."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["0230905SAL", "QUANTITY_ISSUED"] == Decimal("15251598.3271")


def test_values_are_exact_not_approximate_with_unit_price_in_0230905sal(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with unit price in 0230905sal."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["0230905SAL", "UNIT_PRICE"] == Decimal("22013280.06")


def test_values_are_exact_not_approximate_with_unit_price_in_13i0049561(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with unit price in 13i0049561."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["13I0049561", "UNIT_PRICE"] == Decimal("1521.777708")


def test_values_are_exact_not_approximate_with_indexer_percentage_in_13i0049561(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with indexer percentage in 13i0049561."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["13I0049561", "INDEXER_PERCENTAGE"] == Decimal("96")


def test_values_are_exact_not_approximate_with_indexer_percentage_in_24g02736840(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with indexer percentage in 24g02736840."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["24G02736840", "INDEXER_PERCENTAGE"] == Decimal("102.5")


def test_values_are_exact_not_approximate_with_additional_fee_in_11e0014083(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with additional fee in 11e0014083."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["11E0014083", "ADDITIONAL_FEE"] == Decimal("9.8")


def test_values_are_exact_not_approximate_with_unit_price_in_it0125ihthm(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with unit price in it0125ihthm."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["IT0125IHTHM", "UNIT_PRICE"] == Decimal("1")


@pytest.fixture
def ser_row_missing_values_stay_missing(patch_download: None) -> object:
    """Arrange the case below.

    A COE has no ISIN, issue number, percentage, spread or day count: all stay missing.

    Parameters
    ----------
    patch_download : None
        Requested for its setup.

    Returns
    -------
    object
        ser_row, as arranged.
    """
    return BdiInstrumentRegistrationReader(_DATE).read().iloc[0]


def test_missing_values_stay_missing_with_tckr_symb(
    ser_row_missing_values_stay_missing: object,
) -> None:
    """Missing values stay missing with tckr symb."""
    ser_row = ser_row_missing_values_stay_missing

    assert ser_row["TCKR_SYMB"] == "IT0125IHTHM"


@pytest.mark.parametrize(
    "str_col",
    ["ISIN", "ISSUE_NUMBER", "INDEXER_PERCENTAGE", "ADDITIONAL_FEE", "CALCULATION_BASIS"],
)
def test_missing_values_stay_missing_with_missing_value_for_each_col(
    ser_row_missing_values_stay_missing: object, *, str_col: str
) -> None:
    """Missing values stay missing with missing value for each col."""
    ser_row = ser_row_missing_values_stay_missing

    assert pd.isna(ser_row[str_col]), str_col


def test_missing_values_stay_missing_with_indexer(
    ser_row_missing_values_stay_missing: object,
) -> None:
    """Missing values stay missing with indexer."""
    ser_row = ser_row_missing_values_stay_missing

    assert ser_row["INDEXER"] == "SEM REMUNERACAO"


def test_the_serial_number_keeps_its_leading_zero_with_serial_number_in_11e0014083(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """The serial number keeps its leading zero with serial number in 11e0014083."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["11E0014083", "SERIAL_NUMBER"] == "0160"


def test_the_serial_number_keeps_its_leading_zero_with_serial_number_in_it0125ihthm(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """The serial number keeps its leading zero with serial number in it0125ihthm."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["IT0125IHTHM", "SERIAL_NUMBER"] == "0"


def test_a_far_future_maturity_is_a_real_date_with_maturity_in_111260901p(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """A far future maturity is a real date with maturity in 111260901p."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["111260901P", "MATURITY"] == date(2999, 1, 23)


def test_a_far_future_maturity_is_a_real_date_with_maturity_in_it0125ihthm(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """A far future maturity is a real date with maturity in it0125ihthm."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["IT0125IHTHM", "MATURITY"] == date(2030, 9, 16)


def test_flags_and_offer_columns_keep_the_source_text_with_encouraged_in_111260901p(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Flags and offer columns keep the source text with encouraged in 111260901p."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["111260901P", "ENCOURAGED"] == "True"


def test_flags_and_offer_columns_keep_the_source_text_with_encouraged_in_it0125ihthm(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Flags and offer columns keep the source text with encouraged in it0125ihthm."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["IT0125IHTHM", "ENCOURAGED"] == "False"


def test_flags_and_offer_columns_keep_the_source_text_with_effort_in_11e0014083(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Flags and offer columns keep the source text with effort in 11e0014083."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["11E0014083", "EFFORT"] == "True"


def test_flags_and_offer_columns_keep_the_source_text_with_issue_type_in_111260901p(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Flags and offer columns keep the source text with issue type in 111260901p."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["111260901P", "ISSUE_TYPE"] == "PRIVADA"


def test_flags_and_offer_columns_keep_the_source_text_with_offert_in_24g02736840(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Flags and offer columns keep the source text with offert in 24g02736840."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["24G02736840", "OFFERT"] == "AUTOMATICO"


def test_flags_and_offer_columns_keep_the_source_text_with_offert_in_it0125ihthm(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Flags and offer columns keep the source text with offert in it0125ihthm."""
    df_out = df_out_values_are_exact_not_approximate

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


@pytest.fixture
def df_out_a_session_without_data_is_an(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A holiday, or a session B3 did not publish, returns no rows and honours the contract.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _install_download(monkeypatch, dict_pages={})
    return BdiInstrumentRegistrationReader(date(2026, 12, 4)).read()


def test_a_session_without_data_has_no_rows(
    df_out_a_session_without_data_is_an: pd.DataFrame,
) -> None:
    """A session without data has no rows."""
    df_out = df_out_a_session_without_data_is_an

    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(
    df_out_a_session_without_data_is_an: pd.DataFrame,
) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_out_a_session_without_data_is_an

    assert list(df_out.columns[:18]) == list(BDI_INSTRUMENT_REGISTRATION.tuple_required)


def test_read_stamps_this_readers_source_key(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read stamps this readers source key."""
    df_out = df_out_read_follows_the_pages_until_the

    assert (df_out["source_key"] == "bdi_instrument_registration").all()


def test_read_stamps_the_page_url(df_out_read_follows_the_pages_until_the: pd.DataFrame) -> None:
    """Read stamps the page url."""
    df_out = df_out_read_follows_the_pages_until_the

    assert (
        df_out["url"]
        .iloc[0]
        .endswith("/InstrumentRegistration/2026-12-07/2026-12-07/1/1000?sort=TckrSymb")
    )


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiInstrumentRegistrationReader is BdiInstrumentRegistrationReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiInstrumentRegistrationReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiInstrumentRegistrationReader")
