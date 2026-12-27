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


def test_fixture_rows_are_as_wide_as_the_header() -> None:
    """Every excerpt row names a value for each of the 39 header positions."""
    assert len(_COLUMNS) == 39
    assert {len(list_row) for list_row in _PAGE_ONE + _PAGE_TWO} == {39}


def test_reader_is_paginated_and_sorted_by_the_unique_ticker() -> None:
    """The table spans several pages, so the URL asks for the unique ticker order."""
    str_url = BdiInstrumentsDerivativesReader(_DATE).build_url(2)

    assert str_url.endswith("/InstrumentsDerivatives/2026-12-09/2026-12-09/2/1000?sort=TckrSymb")
    assert BdiInstrumentsDerivativesReader.int_max_pages is None


def test_read_follows_the_pages_until_the_first_empty_one(patch_download: list[str]) -> None:
    """Two pages of rows are joined, and the empty third page ends the read."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read()

    assert len(df_out) == 8
    assert [str_url.split("?")[0].rsplit("/", 2)[1] for str_url in patch_download] == [
        "1",
        "2",
        "3",
    ]


@pytest.mark.usefixtures("patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The 39 source columns arrive typed as declared, in the source order."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read()

    assert list(df_out.columns[:39]) == list(BDI_INSTRUMENTS_DERIVATIVES.tuple_required)
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 9)
    assert df_out["XPRTN_DT"].iloc[0] == date(2027, 1, 15)
    for str_col in (
        "BASE_CD",
        "ALLCN_RND_LOT",
        "WDRWL_DAYS",
        "WRKG_DAYS",
        "CLNR_DAYS",
        "OPNG_FUTR_POS_DAY",
    ):
        assert str(df_out[str_col].dtype) == "Int64", str_col
    for str_col in ("CTRCT_MLTPLR", "ASST_QTN_QTY", "EXRC_PRIC", "MTRTY_DT_TRGT_PT"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.mark.usefixtures("patch_download")
def test_values_are_exact_not_approximate() -> None:
    """Decimals equal the source text, whole numbers included."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["DAPF27", "CTRCT_MLTPLR"] == Decimal("0.00025")
    assert df_out.loc["BDO0009Z26C054000", "EXRC_PRIC"] == Decimal("5.4")
    assert df_out.loc["BGIF27C033000", "EXRC_PRIC"] == Decimal("330")
    assert df_out.loc["DAPF27", "MTRTY_DT_TRGT_PT"] == Decimal("100000")
    assert df_out.loc["DAPF27", "BASE_CD"] == 252


@pytest.mark.usefixtures("patch_download")
def test_missing_values_stay_missing() -> None:
    """A future has no option terms: they stay missing, never zero."""
    ser_row = BdiInstrumentsDerivativesReader(_DATE).read().iloc[0]

    assert ser_row["TCKR_SYMB"] == "ABEVOF27"
    for str_col in ("OPTN_TP", "EXRC_PRIC", "OPTN_STYLE", "OPNG_POS_LMT_DT", "BASE_CD"):
        assert pd.isna(ser_row[str_col]), str_col


@pytest.mark.usefixtures("patch_download")
def test_option_terms_and_flag_spelling_are_kept_as_sent() -> None:
    """The premium flag arrives as ``True`` or ``true``; the reader does not normalise it."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["BGIF27C033000", "PRM_UPFRNT_IND"] == "True"
    assert df_out.loc["BDO0009Z26C054000", "PRM_UPFRNT_IND"] == "true"
    assert df_out.loc["DAPF27", "REQRD_CONVS_IND"] == "true"
    assert df_out.loc["BGIF27C033000", "OPTN_STYLE"] == "AMER"
    assert df_out.loc["BDO0009Z26C054000", "OPNG_POS_LMT_DT"] == date(2026, 12, 8)


@pytest.mark.usefixtures("patch_download")
def test_a_strategy_keeps_both_legs_and_a_numeric_looking_category() -> None:
    """Leg sides and underlyings arrive, and the category ``61`` stays text."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["AF1Z26F27", "SD_TP_CD1"] == "BUYI"
    assert df_out.loc["AF1Z26F27", "UNDRLYG_TCKR_SYMB2"] == "AFSZ26"
    assert df_out.loc["FRP0", "OPNG_FUTR_POS_DAY"] == 0
    assert df_out.loc["DITF27", "SCTY_CTGY_NM"] == "61"


@pytest.mark.usefixtures("patch_download")
def test_delivery_notice_window_is_read_as_dates() -> None:
    """A physical-delivery contract carries its notice window."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["CNLF27", "DLVRY_NTCE_START_DT"] == date(2027, 1, 5)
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


def test_an_added_source_column_flows_through_without_raising(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A 40th column B3 adds is not a read error: ``bool_full_column`` never gates the read."""
    list_rows = [[*list_row, "x"] for list_row in _PAGE_ONE]
    _install_download(
        monkeypatch, dict_pages={1: json.dumps(list_rows)}, list_columns=[*_COLUMNS, "NewField"]
    )

    df_out = BdiInstrumentsDerivativesReader(_DATE).read()

    assert "NEW_FIELD" in df_out.columns
    assert BDI_INSTRUMENTS_DERIVATIVES.bool_full_column


def test_a_missing_source_column_raises_contract_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A 38-column header (one column dropped) raises ``ContractError``."""
    list_rows = [list_row[:-1] for list_row in _PAGE_ONE]
    _install_download(
        monkeypatch, dict_pages={1: json.dumps(list_rows)}, list_columns=_COLUMNS[:-1]
    )

    with pytest.raises(ContractError):
        BdiInstrumentsDerivativesReader(_DATE).read()


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday, or a session B3 did not publish, returns no rows and honours the contract."""
    _install_download(monkeypatch, dict_pages={})

    df_out = BdiInstrumentsDerivativesReader(date(2026, 11, 20)).read()

    assert df_out.empty
    assert list(df_out.columns[:39]) == list(BDI_INSTRUMENTS_DERIVATIVES.tuple_required)


@pytest.mark.usefixtures("patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the first page's URL."""
    df_out = BdiInstrumentsDerivativesReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_instruments_derivatives").all()
    assert (
        df_out["url"]
        .iloc[0]
        .endswith("/InstrumentsDerivatives/2026-12-09/2026-12-09/1/1000?sort=TckrSymb")
    )


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiInstrumentsDerivativesReader is BdiInstrumentsDerivativesReader
    assert "BdiInstrumentsDerivativesReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiInstrumentsDerivativesReader")
