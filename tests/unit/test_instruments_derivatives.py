"""Unit tests for the BDI derivatives instruments reader.

The fixture rows are excerpts of the **live** ``InstrumentsDerivatives`` response of session
2026-12-09 (queried the same day), irregularities kept: whole numbers where decimals are usual
(``ExrcPric`` ``330`` beside ``5.4``), a contract multiplier of ``0.00025``, the ``True``/``true``
spelling of the premium flag, the lowercase ``true`` of the conversion flag, and a
category (``SctyCtgyNm``) that is the text ``61``.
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
from opendata_b3._internal.config.contracts import BDI_INSTRUMENTS_DERIVATIVES
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.daily_bulletin import BdiInstrumentsDerivativesReader


_DATE = date(2026, 12, 9)
# The header exactly as the API sends it (39 names).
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
    list_urls: list[str] = []
    str_columns = json.dumps([{"name": str_name} for str_name in list_columns or _COLUMNS])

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
        str_values = dict_pages.get(int_page, "[]")
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            f'{{"table": {{"columns": {str_columns}, "values": {str_values}}}}}', encoding="utf-8"
        )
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
    return _install_download(monkeypatch, dict_pages={1: _PAGE_ONE_JSON, 2: _PAGE_TWO_JSON})


def test_fixture_rows_are_as_wide_as_the_header_with_39_rows() -> None:
    """Fixture rows are as wide as the header with 39 rows."""
    assert len(_COLUMNS) == 39


def test_fixture_rows_are_as_wide_as_the_header_checking_len_list_row_for_list() -> None:
    """Fixture rows are as wide as the header checking len list row for list."""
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


@pytest.mark.usefixtures("str_url_reader_is_paginated_and_sorted_by")
def test_reader_is_paginated_and_sorted_by_the_unique_ticker_with_max_pages_unset() -> None:
    """Reader is paginated and sorted by the unique ticker with max pages unset."""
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


def test_read_follows_the_pages_until_the_first_empty_one_with_8_rows(
    df_out_read_follows_the_pages_until_the: pd.DataFrame,
) -> None:
    """Read follows the pages until the first empty one with 8 rows."""
    df_out = df_out_read_follows_the_pages_until_the

    assert len(df_out) == 8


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
def test_read_returns_the_contract_columns_typed_checking_str_df_out_for_each_col(
    df_out_read_follows_the_pages_until_the: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns the contract columns typed checking str df out for each col."""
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
    return BdiInstrumentsDerivativesReader(_DATE).read().set_index("TCKR_SYMB")


def test_values_are_exact_not_approximate_with_ctrct_mltplr_in_dapf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with ctrct mltplr in dapf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["DAPF27", "CTRCT_MLTPLR"] == Decimal("0.00025")


def test_values_are_exact_not_approximate_with_exrc_pric_in_bdo0009z26c054000(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with exrc pric in bdo0009z26c054000."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["BDO0009Z26C054000", "EXRC_PRIC"] == Decimal("5.4")


def test_values_are_exact_not_approximate_with_exrc_pric_in_bgif27c033000(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with exrc pric in bgif27c033000."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["BGIF27C033000", "EXRC_PRIC"] == Decimal("330")


def test_values_are_exact_not_approximate_with_mtrty_dt_trgt_pt_in_dapf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with mtrty dt trgt pt in dapf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["DAPF27", "MTRTY_DT_TRGT_PT"] == Decimal("100000")


def test_values_are_exact_not_approximate_with_base_cd_in_dapf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Values are exact not approximate with base cd in dapf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["DAPF27", "BASE_CD"] == 252


@pytest.fixture
def ser_row_missing_values_stay_missing(patch_download: None) -> object:
    """Arrange this case: a future has no option terms: they stay missing, never zero.

    Parameters
    ----------
    patch_download : None
        Requested for its setup.

    Returns
    -------
    object
        ser_row, as arranged.
    """
    return BdiInstrumentsDerivativesReader(_DATE).read().iloc[0]


def test_missing_values_stay_missing_with_tckr_symb(
    ser_row_missing_values_stay_missing: object,
) -> None:
    """Missing values stay missing with tckr symb."""
    ser_row = ser_row_missing_values_stay_missing

    assert ser_row["TCKR_SYMB"] == "ABEVOF27"


@pytest.mark.parametrize(
    "str_col", ["OPTN_TP", "EXRC_PRIC", "OPTN_STYLE", "OPNG_POS_LMT_DT", "BASE_CD"]
)
def test_missing_values_stay_missing_with_missing_value_for_each_col(
    ser_row_missing_values_stay_missing: object, *, str_col: str
) -> None:
    """Missing values stay missing with missing value for each col."""
    ser_row = ser_row_missing_values_stay_missing

    assert pd.isna(ser_row[str_col]), str_col


def test_option_terms_and_flag_spelling_are_with_prm_upfrnt_ind_in_bgif27c033000(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Option terms and flag spelling are with prm upfrnt ind in bgif27c033000."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["BGIF27C033000", "PRM_UPFRNT_IND"] == "True"


def test_option_terms_and_flag_spelling_are_with_prm_upfrnt_ind_in_bdo0009z26c054000(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Option terms and flag spelling are with prm upfrnt ind in bdo0009z26c054000."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["BDO0009Z26C054000", "PRM_UPFRNT_IND"] == "true"


def test_option_terms_and_flag_spelling_are_kept_as_with_reqrd_convs_ind_in_dapf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Option terms and flag spelling are kept as with reqrd convs ind in dapf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["DAPF27", "REQRD_CONVS_IND"] == "true"


def test_option_terms_and_flag_spelling_are_kept_as_with_optn_style_in_bgif27c033000(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Option terms and flag spelling are kept as with optn style in bgif27c033000."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["BGIF27C033000", "OPTN_STYLE"] == "AMER"


def test_option_terms_and_flag_spelling_with_opng_pos_lmt_dt_in_bdo0009z26c054000(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Option terms and flag spelling with opng pos lmt dt in bdo0009z26c054000."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["BDO0009Z26C054000", "OPNG_POS_LMT_DT"] == date(2026, 12, 8)


def test_a_strategy_keeps_both_legs_and_a_numeric_with_sd_tp_cd1_in_af1z26f27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """A strategy keeps both legs and a numeric with sd tp cd1 in af1z26f27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["AF1Z26F27", "SD_TP_CD1"] == "BUYI"


def test_a_strategy_keeps_both_legs_and_a_with_undrlyg_tckr_symb2_in_af1z26f27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """A strategy keeps both legs and a with undrlyg tckr symb2 in af1z26f27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["AF1Z26F27", "UNDRLYG_TCKR_SYMB2"] == "AFSZ26"


def test_a_strategy_keeps_both_legs_and_a_numeric_with_opng_futr_pos_day_in_frp0(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """A strategy keeps both legs and a numeric with opng futr pos day in frp0."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["FRP0", "OPNG_FUTR_POS_DAY"] == 0


def test_a_strategy_keeps_both_legs_and_a_numeric_with_scty_ctgy_nm_in_ditf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """A strategy keeps both legs and a numeric with scty ctgy nm in ditf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["DITF27", "SCTY_CTGY_NM"] == "61"


def test_delivery_notice_window_is_read_as_dates_with_dlvry_ntce_start_dt_in_cnlf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Delivery notice window is read as dates with dlvry ntce start dt in cnlf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["CNLF27", "DLVRY_NTCE_START_DT"] == date(2027, 1, 5)


def test_delivery_notice_window_is_read_as_dates_with_dlvry_tp_nm_in_cnlf27(
    df_out_values_are_exact_not_approximate: pd.DataFrame,
) -> None:
    """Delivery notice window is read as dates with dlvry tp nm in cnlf27."""
    df_out = df_out_values_are_exact_not_approximate

    assert df_out.loc["CNLF27", "DLVRY_TP_NM"] == "Physical Delivery"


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


def test_an_added_source_column_flows_through_without_raising_with_new_field(
    df_out_an_added_source_column_flows_through: pd.DataFrame,
) -> None:
    """An added source column flows through without raising with new field."""
    df_out = df_out_an_added_source_column_flows_through

    assert "NEW_FIELD" in df_out.columns


@pytest.mark.usefixtures("df_out_an_added_source_column_flows_through")
def test_an_added_source_column_flows_with_bdi_instruments_derivatives_bool_full() -> None:
    """An added source column flows with bdi instruments derivatives bool full."""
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
