"""Unit tests for the BDI derivatives instruments reader.

The fixture rows are excerpts of the **live** ``InstrumentsDerivatives`` response of session
2026-12-09 (queried the same day), irregularities kept: whole numbers where decimals are usual
(``ExrcPric`` ``330`` beside ``5.4``), a contract multiplier of ``0.00025``, the ``True``/``true``
spelling of the premium flag, the lowercase ``true`` of the conversion flag, and a
category (``SctyCtgyNm``) that is the text ``61``.

``_COLUMNS`` is the header exactly as the API sends it (39 names).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json

import pandas as pd
import pytest
from served_downloads import serve_bdi

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_INSTRUMENTS_DERIVATIVES
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.daily_bulletin import BdiInstrumentsDerivativesReader


_DATE = date(2026, 12, 9)
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "Asst",
    "AsstDesc",
    "SgmtNm",
    "MktNm",
    "SctyCtgyNm",
    "XprtnDt",
    "XprtnCd",
    "TradgStartDt",
    "TradgEndDt",
    "BaseCd",
    "ConvsCritNm",
    "MtrtyDtTrgtPt",
    "ReqrdConvsInd",
    "ISIN",
    "CFICd",
    "DlvryNtceStartDt",
    "DlvryNtceEndDt",
    "OptnTp",
    "CtrctMltplr",
    "AsstQtnQty",
    "AllcnRndLot",
    "TradgCcy",
    "DlvryTpNm",
    "WdrwlDays",
    "WrkgDays",
    "ClnrDays",
    "RlvrBasePricNm",
    "OpngFutrPosDay",
    "SdTpCd1",
    "UndrlygTckrSymb1",
    "SdTpCd2",
    "UndrlygTckrSymb2",
    "ExrcPric",
    "OptnStyle",
    "ValTpNm",
    "PrmUpfrntInd",
    "OpngPosLmtDt",
]
_BASE_DT = "2026-12-09T00:00:00"


def _row(**dict_fields: object) -> list[object]:
    """Build one 39-position row from the fields it populates; the rest are ``null``.

    Parameters
    ----------
    **dict_fields : object
        Source field name to value, using the API's PascalCase names.

    Returns
    -------
    list of object
        The positional row, in header order.
    """
    dict_all = {"RptDt": _BASE_DT} | dict_fields
    return [dict_all.get(str_name) for str_name in _COLUMNS]


_PAGE_ONE = [
    _row(
        TckrSymb="ABEVOF27",
        Asst="ABEVO",
        AsstDesc="FUTURO DE ABEV3",
        SgmtNm="FINANCIAL",
        MktNm="FUTURE",
        SctyCtgyNm="STOCK FUTURE",
        XprtnDt="2027-01-15T00:00:00",
        XprtnCd="F27",
        TradgStartDt="2026-11-16T00:00:00",
        TradgEndDt="2027-01-15T00:00:00",
        ISIN="BRABEV310043",
        CFICd="FFSCSX",
        CtrctMltplr=1,
        AsstQtnQty=1,
        AllcnRndLot=100,
        TradgCcy="BRL",
        DlvryTpNm="Financial",
        WdrwlDays=25,
        WrkgDays=23,
        ClnrDays=37,
        ValTpNm="Price",
    ),
    _row(
        TckrSymb="BDO0009Z26C054000",
        Asst="BDO",
        AsstDesc="Opções Binárias de Dólar Spot",
        SgmtNm="FINANCIAL",
        MktNm="OPTIONS ON SPOT",
        XprtnDt=_BASE_DT,
        XprtnCd="ZV9T",
        TradgStartDt="2026-12-01T00:00:00",
        TradgEndDt=_BASE_DT,
        ISIN="BRBMEFBD1X42",
        CFICd="OCEMCS",
        OptnTp="Call",
        CtrctMltplr=1,
        AsstQtnQty=1,
        AllcnRndLot=1,
        TradgCcy="BRL",
        WdrwlDays=0,
        WrkgDays=0,
        ClnrDays=0,
        ExrcPric=5.4,
        OptnStyle="EURO",
        PrmUpfrntInd="true",
        OpngPosLmtDt="2026-12-08T00:00:00",
    ),
    _row(
        TckrSymb="BGIF27C033000",
        Asst="BGI",
        AsstDesc="Boi Gordo",
        SgmtNm="AGRIBUSINESS",
        MktNm="OPTIONS ON FUTURE",
        XprtnDt="2027-01-29T00:00:00",
        XprtnCd="FWKX",
        TradgStartDt="2026-09-23T00:00:00",
        TradgEndDt="2027-01-29T00:00:00",
        ISIN="BRBMEFBC0486",
        CFICd="OCAFPS",
        OptnTp="Call",
        CtrctMltplr=330,
        AsstQtnQty=1,
        AllcnRndLot=1,
        TradgCcy="BRL",
        WdrwlDays=35,
        WrkgDays=33,
        ClnrDays=51,
        ExrcPric=330,
        OptnStyle="AMER",
        PrmUpfrntInd="True",
        OpngPosLmtDt="2027-01-28T00:00:00",
    ),
    _row(
        TckrSymb="DAPF27",
        Asst="DAP",
        AsstDesc="Cupom de IPCA",
        SgmtNm="FINANCIAL",
        MktNm="FUTURE",
        XprtnDt="2027-01-15T00:00:00",
        XprtnCd="F27",
        TradgStartDt="2025-01-16T00:00:00",
        TradgEndDt="2027-01-14T00:00:00",
        BaseCd=252,
        ConvsCritNm="Exponential",
        MtrtyDtTrgtPt=100000,
        ReqrdConvsInd="true",
        ISIN="BRBMEFDAP4Y9",
        CFICd="FFDCSX",
        CtrctMltplr=0.00025,
        AsstQtnQty=1,
        AllcnRndLot=1,
        TradgCcy="BRL",
        DlvryTpNm="Financial",
        WdrwlDays=25,
        WrkgDays=23,
        ClnrDays=37,
        ValTpNm="Rate",
    ),
]
_PAGE_TWO = [
    _row(
        TckrSymb="AF1Z26F27",
        Asst="AF1",
        AsstDesc="ROLAGEM DE AFS",
        SgmtNm="FINANCIAL",
        MktNm="FUTURE",
        SctyCtgyNm="ROLLOVER",
        XprtnDt="2026-12-15T00:00:00",
        XprtnCd="Z6F7",
        TradgStartDt="2026-11-17T00:00:00",
        TradgEndDt="2026-12-14T00:00:00",
        ISIN="BRBMEFAF1268",
        CFICd="KFXXXX",
        AllcnRndLot=1,
        TradgCcy="ZAR",
        RlvrBasePricNm="Last Price",
        SdTpCd1="BUYI",
        UndrlygTckrSymb1="AFSF27",
        SdTpCd2="SELL",
        UndrlygTckrSymb2="AFSZ26",
    ),
    _row(
        TckrSymb="CNLF27",
        Asst="CNL",
        AsstDesc="FUTURO CONILON",
        SgmtNm="AGRIBUSINESS",
        MktNm="FUTURE",
        XprtnDt="2027-01-21T00:00:00",
        XprtnCd="F27",
        TradgStartDt="2026-09-09T00:00:00",
        TradgEndDt="2027-01-21T00:00:00",
        ISIN="BRBMEFCNL1I8",
        CFICd="FCMPSX",
        DlvryNtceStartDt="2027-01-05T00:00:00",
        DlvryNtceEndDt="2027-01-21T00:00:00",
        CtrctMltplr=100,
        AsstQtnQty=1,
        AllcnRndLot=1,
        TradgCcy="BRL",
        DlvryTpNm="Physical Delivery",
        WdrwlDays=29,
        WrkgDays=27,
        ClnrDays=43,
        ValTpNm="Price",
    ),
    _row(
        TckrSymb="FRP0",
        Asst="FRP",
        AsstDesc="Forward Points com Dólar Comercial",
        SgmtNm="FINANCIAL",
        MktNm="FUTURE",
        SctyCtgyNm="FORWARD POINTS",
        XprtnDt="2026-12-29T00:00:00",
        XprtnCd="FRP0",
        TradgStartDt="2026-11-27T00:00:00",
        TradgEndDt="2026-12-29T00:00:00",
        ISIN="BRBMEFFRP099",
        CFICd="KFMCSX",
        CtrctMltplr=1000,
        AllcnRndLot=1,
        TradgCcy="BRL",
        OpngFutrPosDay=0,
        SdTpCd1="BUYI",
        UndrlygTckrSymb1="DOLF27",
    ),
    _row(
        TckrSymb="DITF27",
        Asst="DIT",
        AsstDesc="DIT - TAS DI1",
        SgmtNm="FINANCIAL",
        MktNm="FUTURE",
        SctyCtgyNm="61",
        XprtnDt="2027-01-04T00:00:00",
        XprtnCd="F27",
        TradgStartDt="2022-11-25T00:00:00",
        TradgEndDt="2026-12-30T00:00:00",
        ISIN="BRBMEFDIT095",
        CFICd="KMXXXX",
        AllcnRndLot=1,
        TradgCcy="BRL",
        SdTpCd1="BUYI",
        UndrlygTckrSymb1="DI1F27",
    ),
]
_PAGE_ONE_JSON = json.dumps(_PAGE_ONE)
_PAGE_TWO_JSON = json.dumps(_PAGE_TWO)


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_pages: dict[int, str],
    list_columns: list[str] | None = None,
) -> list[str]:
    """Serve ``dict_pages`` by page number and an empty page after them.

    The rows are written as raw JSON text so a decimal such as ``0.00025`` reaches the reader as
    the source's own text, exactly as the real response does.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    dict_pages : dict of {int: str}
        JSON text of each page's rows, keyed by the 1-indexed page number.
    list_columns : list of str, optional
        Header to serve instead of the 39 source names, to simulate drift.

    Returns
    -------
    list of str
        The URLs requested, in order, filled as the reader runs.
    """
    return serve_bdi(monkeypatch, list_columns=list_columns or _COLUMNS, dict_pages=dict_pages)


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
    return _install_download(monkeypatch, dict_pages={1: _PAGE_ONE_JSON, 2: _PAGE_TWO_JSON})


def test_fixture_rows_are_as_wide_as_the_header_has_39_columns() -> None:
    """Fixture rows are as wide as the header has 39 columns."""
    int_columns_of_the_derivatives_instruments_header = 39
    assert len(_COLUMNS) == int_columns_of_the_derivatives_instruments_header


def test_every_fixture_row_is_as_wide_as_the_header() -> None:
    """Every fixture row is as wide as the header."""
    assert {len(list_row) for list_row in _PAGE_ONE + _PAGE_TWO} == {39}


@pytest.fixture
def str_url_reader_is_paginated_and_sorted_by() -> str:
    """Arrange the case below.

    The table spans several pages, so the URL asks for the unique ticker order.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiInstrumentsDerivativesReader(_DATE).build_url(2)


def test_reader_is_paginated_and_sorted_ending_in_instrumentsderivatives_2026_12_09(
    str_url_reader_is_paginated_and_sorted_by: str,
) -> None:
    """Reader is paginated and sorted ending in instrumentsderivatives 2026 12 09."""
    str_url = str_url_reader_is_paginated_and_sorted_by

    assert str_url.endswith("/InstrumentsDerivatives/2026-12-09/2026-12-09/2/1000?sort=TckrSymb")


def test_reader_is_paginated_and_sorted_by_the_unique_ticker_has_no_page_limit() -> None:
    """Reader is paginated and sorted by the unique ticker has no page limit."""
    assert BdiInstrumentsDerivativesReader.int_max_pages is None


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
    return BdiInstrumentsDerivativesReader(_DATE).read()


def test_read_follows_the_pages_until_the_first_empty_one_returns_8_rows(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read follows the pages until the first empty one returns 8 rows."""
    df_out = df_out_read_follows_the_pages_until_the
    assert len(df_out) == len(_PAGE_ONE + _PAGE_TWO)


@pytest.mark.usefixtures("df_out_read_follows_the_pages_until_the")
def test_read_requests_pages_until_the_first_empty_one(
    patch_download: list[str],
) -> None:
    """Read requests pages until the first empty one."""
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

    assert list(df_out.columns[:39]) == list(BDI_INSTRUMENTS_DERIVATIVES.tuple_required)


def test_read_returns_the_typed_rpt_dt_of_the_first_row(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read returns the typed rpt dt of the first row."""
    df_out = df_out_read_follows_the_pages_until_the

    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 9)


def test_read_returns_the_typed_xprtn_dt_of_the_first_row(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read returns the typed xprtn dt of the first row."""
    df_out = df_out_read_follows_the_pages_until_the

    assert df_out["XPRTN_DT"].iloc[0] == date(2027, 1, 15)


@pytest.mark.parametrize(
    "str_col",
    ["BASE_CD", "ALLCN_RND_LOT", "WDRWL_DAYS", "WRKG_DAYS", "CLNR_DAYS", "OPNG_FUTR_POS_DAY"],
)
def test_read_types_the_integer_columns(
    df_out_read_follows_the_pages_until_the: pd.DataFrame, *, str_col: str
) -> None:
    """Read types the integer columns."""
    df_out = df_out_read_follows_the_pages_until_the

    assert str(df_out[str_col].dtype) == "Int64", str_col


@pytest.mark.parametrize(
    "str_col", ["CTRCT_MLTPLR", "ASST_QTN_QTY", "EXRC_PRIC", "MTRTY_DT_TRGT_PT"]
)
def test_read_returns_decimals_for_each_col(
    df_out_read_follows_the_pages_until_the: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns decimals for each col."""
    df_out = df_out_read_follows_the_pages_until_the

    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.fixture
def df_out_values_are_exact_not_approximate(patch_download: list[str]) -> pd.DataFrame:
    """Arrange this case: decimals equal the source text, whole numbers included.

    Parameters
    ----------
    patch_download : list[str]
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiInstrumentsDerivativesReader(_DATE).read().set_index("TCKR_SYMB")


@pytest.mark.parametrize(
    ("tuple_cell", "expected"),
    [
        (("DAPF27", "CTRCT_MLTPLR"), Decimal("0.00025")),
        (("BDO0009Z26C054000", "EXRC_PRIC"), Decimal("5.4")),
        (("BGIF27C033000", "EXRC_PRIC"), Decimal("330")),
        (("DAPF27", "MTRTY_DT_TRGT_PT"), Decimal("100000")),
        (("BDO0009Z26C054000", "OPNG_POS_LMT_DT"), date(2026, 12, 8)),
        (("CNLF27", "DLVRY_NTCE_START_DT"), date(2027, 1, 5)),
    ],
)
def test_values_are_exact_not_approximate_reads_each_expected_value(
    df_out_values_are_exact_not_approximate: pd.DataFrame, *, tuple_cell: tuple, expected: object
) -> None:
    """Values are exact not approximate reads each expected value."""
    df_out = df_out_values_are_exact_not_approximate
    assert df_out.loc[tuple_cell] == expected


@pytest.mark.parametrize(
    ("tuple_cell", "expected"), [(("DAPF27", "BASE_CD"), 252), (("FRP0", "OPNG_FUTR_POS_DAY"), 0)]
)
def test_exact_values_are_read_for_each_ticker(
    df_out_values_are_exact_not_approximate: pd.DataFrame, *, tuple_cell: tuple, expected: object
) -> None:
    """The base code and opening position of each ticker are exact."""
    df_out = df_out_values_are_exact_not_approximate
    assert df_out.loc[tuple_cell] == expected


@pytest.fixture
def ser_row_missing_values_stay_missing(patch_download: list[str]) -> object:
    """Arrange this case: a future has no option terms: they stay missing, never zero.

    Parameters
    ----------
    patch_download : list[str]
        Requested for its setup.

    Returns
    -------
    object
        ser_row, as arranged.
    """
    return BdiInstrumentsDerivativesReader(_DATE).read().iloc[0]


def test_missing_values_stay_missing_tckr_symb_is_abevof27(
    ser_row_missing_values_stay_missing: object,
) -> None:
    """Missing values stay missing tckr symb is abevof27."""
    ser_row = ser_row_missing_values_stay_missing
    assert ser_row["TCKR_SYMB"] == "ABEVOF27"


@pytest.mark.parametrize(
    "str_col", ["OPTN_TP", "EXRC_PRIC", "OPTN_STYLE", "OPNG_POS_LMT_DT", "BASE_CD"]
)
def test_missing_values_stay_missing_each_col_is_missing(
    ser_row_missing_values_stay_missing: object, *, str_col: str
) -> None:
    """Missing values stay missing each col is missing."""
    ser_row = ser_row_missing_values_stay_missing
    assert pd.isna(ser_row[str_col]), str_col


@pytest.mark.parametrize(
    ("tuple_cell", "expected"),
    [
        (("BGIF27C033000", "PRM_UPFRNT_IND"), "True"),
        (("BDO0009Z26C054000", "PRM_UPFRNT_IND"), "true"),
        (("DAPF27", "REQRD_CONVS_IND"), "true"),
        (("BGIF27C033000", "OPTN_STYLE"), "AMER"),
        (("AF1Z26F27", "SD_TP_CD1"), "BUYI"),
        (("AF1Z26F27", "UNDRLYG_TCKR_SYMB2"), "AFSZ26"),
        (("DITF27", "SCTY_CTGY_NM"), "61"),
        (("CNLF27", "DLVRY_TP_NM"), "Physical Delivery"),
    ],
)
def test_option_terms_and_flag_spelling_are_reads_each_expected_value(
    df_out_values_are_exact_not_approximate: pd.DataFrame, *, tuple_cell: tuple, expected: object
) -> None:
    """Option terms and flag spelling are reads each expected value."""
    df_out = df_out_values_are_exact_not_approximate
    assert df_out.loc[tuple_cell] == expected


@pytest.mark.usefixtures("patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read()
    set_provenance = set(BDI_INSTRUMENTS_DERIVATIVES.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiInstrumentsDerivativesReader.dict_dtypes)
        | set(BdiInstrumentsDerivativesReader.list_date_cols)
        | set(BdiInstrumentsDerivativesReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.fixture
def df_out_an_added_source_column_flows_through(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A 40th column B3 adds is not a read error: ``bool_full_column`` never gates the read.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    list_rows = [[*list_row, "x"] for list_row in _PAGE_ONE]
    _install_download(
        monkeypatch, dict_pages={1: json.dumps(list_rows)}, list_columns=[*_COLUMNS, "NewField"]
    )
    return BdiInstrumentsDerivativesReader(_DATE).read()


def test_an_added_source_column_flows_through_without_raising_columns_includes_new_field(
    df_out_an_added_source_column_flows_through: pd.DataFrame,
) -> None:
    """An added source column flows through without raising columns includes new field."""
    df_out = df_out_an_added_source_column_flows_through
    assert "NEW_FIELD" in df_out.columns


def test_an_added_source_column_flows_full_column_is_true() -> None:
    """An added source column flows full column is true."""
    assert BDI_INSTRUMENTS_DERIVATIVES.bool_full_column


def test_a_missing_source_column_raises_contract_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A 38-column header (one column dropped) raises ``ContractError``."""
    list_rows = [list_row[:-1] for list_row in _PAGE_ONE]
    _install_download(
        monkeypatch, dict_pages={1: json.dumps(list_rows)}, list_columns=_COLUMNS[:-1]
    )

    with pytest.raises(ContractError):
        BdiInstrumentsDerivativesReader(_DATE).read()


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
    return BdiInstrumentsDerivativesReader(date(2026, 11, 20)).read()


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

    assert list(df_out.columns[:39]) == list(BDI_INSTRUMENTS_DERIVATIVES.tuple_required)


def test_read_stamps_this_readers_source_key(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read stamps this readers source key."""
    df_out = df_out_read_follows_the_pages_until_the

    assert (df_out["source_key"] == "bdi_instruments_derivatives").all()


def test_read_stamps_the_page_url(df_out_read_follows_the_pages_until_the: pd.DataFrame) -> None:
    """Read stamps the page url."""
    df_out = df_out_read_follows_the_pages_until_the

    assert (
        df_out["url"]
        .iloc[0]
        .endswith("/InstrumentsDerivatives/2026-12-09/2026-12-09/1/1000?sort=TckrSymb")
    )


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiInstrumentsDerivativesReader is BdiInstrumentsDerivativesReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiInstrumentsDerivativesReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiInstrumentsDerivativesReader")
