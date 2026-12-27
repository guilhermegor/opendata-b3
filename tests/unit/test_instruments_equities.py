"""Unit tests for the BDI equities instruments reader.

The fixture rows are excerpts of the **live** ``InstrumentsEquities`` response of session
2026-12-09 (queried 2026-12-10), irregularities kept: whole numbers where decimals are usual
(``ExrcPric`` ``1500`` beside ``23.25``), the ``9999-12-31`` "no end" sentinel date, option
expirations stamped ``T20:59:59``, padded text (``"PN  ED  N2"``), accents (``"ALLIANÇA"``) and
rows with only the leading fields populated.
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
from opendata_b3._internal.config.contracts import BDI_INSTRUMENTS_EQUITIES
from opendata_b3.daily_bulletin import BdiInstrumentsEquitiesReader


_DATE = date(2026, 12, 9)
# The header exactly as the API sends it (31 names).
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "Asst",
    "AsstDesc",
    "SgmtNm",
    "MktNm",
    "SctyCtgyNm",
    "XprtnDt",
    "TradgStartDt",
    "TradgEndDt",
    "ISIN",
    "CFICd",
    "OptnTp",
    "AllcnRndLot",
    "TradgCcy",
    "DlvryTpNm",
    "ExrcPric",
    "OptnStyle",
    "PrmUpfrntInd",
    "DstrbtnId",
    "PricFctr",
    "DaysToSttlm",
    "SrsTpNm",
    "PrtcnFlg",
    "AutomtcExrcInd",
    "SpcfctnCd",
    "CrpnNm",
    "CorpActnStartDt",
    "CtdyTrtmntTpNm",
    "MktCptlstn",
    "CorpGovnLvlNm",
]
_BASE_DT = "2026-12-09T00:00:00"
_NO_END = "9999-12-31T00:00:00"


def _row(**dict_fields: object) -> list[object]:
    """Build one 31-position row from the fields it populates; the rest are ``null``.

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
        TckrSymb="003H11",
        Asst="003H",
        AsstDesc="FII KINEA COCI",
        SgmtNm="CASH",
        MktNm="EQUITY-CASH",
        SctyCtgyNm="FUNDS",
        TradgStartDt=_NO_END,
        TradgEndDt=_NO_END,
        ISIN="BR003HCTF006",
        CFICd="CICGRY",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DstrbtnId=100,
        PricFctr=1,
        DaysToSttlm=2,
        SpcfctnCd="CI",
        CrpnNm="KINEA CO-INVESTIMENTO FDO INV IMOB",
        CorpActnStartDt=_NO_END,
        CtdyTrtmntTpNm="FUNGIBLE",
        MktCptlstn=15000,
    ),
    _row(
        TckrSymb="PETR4",
        Asst="PETR",
        AsstDesc="PETROBRAS   PN  ED  N2",
        SgmtNm="CASH",
        MktNm="EQUITY-CASH",
        SctyCtgyNm="SHARES",
        TradgStartDt="2026-12-08T00:00:00",
        TradgEndDt=_NO_END,
        ISIN="BRPETRACNPR6",
        CFICd="EPNNPR",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DstrbtnId=231,
        PricFctr=1,
        DaysToSttlm=2,
        SpcfctnCd="PN  ED  N2",
        CrpnNm="PETROLEO BRASILEIRO S.A. PETROBRAS",
        CorpActnStartDt=_NO_END,
        CtdyTrtmntTpNm="FUNGIBLE",
        MktCptlstn=5446501379,
        CorpGovnLvlNm="NIVEL 2",
    ),
    _row(
        TckrSymb="A1AP34M",
        Asst="A1AP",
        AsstDesc="ADVANCE AUTODRN",
        SgmtNm="Equity Block Trading Lot",
        MktNm="EQUITY-CASH",
        SctyCtgyNm="BDR",
        TradgStartDt="2026-10-08T00:00:00",
        TradgEndDt=_NO_END,
        ISIN="BRA1APBDR001",
        CFICd="EDSXPR",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DstrbtnId=128,
        PricFctr=1,
        DaysToSttlm=2,
        SpcfctnCd="DRN",
        CrpnNm="ADVANCE AUTO PARTS INC",
        CorpActnStartDt=_NO_END,
        CtdyTrtmntTpNm="FUNGIBLE",
        MktCptlstn=964800000,
    ),
    _row(
        TckrSymb="03BK11",
        Asst="03BK",
        SgmtNm="FORWARD",
        MktNm="FIXED INCOME",
        TradgEndDt=_NO_END,
        ISIN="BR03BKCTF019",
        AllcnRndLot=1,
        TradgCcy="BRL",
        PricFctr=1,
        DaysToSttlm=1,
    ),
    _row(
        TckrSymb="A1MD34T",
        Asst="A1MD",
        AsstDesc="ADVANCED MICDRN",
        SgmtNm="EQUITY FORWARD",
        MktNm="EQUITY-DERIVATE",
        SctyCtgyNm="COMMON EQUITIES FORWARD",
        TradgStartDt="2019-12-16T00:00:00",
        TradgEndDt=_NO_END,
        ISIN="BRA1MDTNR003",
        CFICd="JESXFP",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DstrbtnId=101,
        PricFctr=1,
        SpcfctnCd="ADVANCED MICDRN",
        CrpnNm="ADVANCED MICRO DEVICES INC",
        CtdyTrtmntTpNm="NON FUNGIBLE",
    ),
]
_PAGE_TWO = [
    _row(
        TckrSymb="A1MDA315",
        Asst="A1MD34",
        AsstDesc="A1MD",
        SgmtNm="EQUITY CALL",
        MktNm="EQUITY-DERIVATE",
        SctyCtgyNm="OPTION ON EQUITIES",
        XprtnDt="2027-01-15T20:59:59",
        TradgStartDt="2026-10-14T00:00:00",
        TradgEndDt="2027-01-15T20:59:59",
        ISIN="BRA1MD9A0156",
        CFICd="OCESPS",
        OptnTp="Call",
        AllcnRndLot=10,
        TradgCcy="BRL",
        DlvryTpNm="FINANCIAL",
        ExrcPric=315,
        OptnStyle="EURO",
        PrmUpfrntInd="true",
        DstrbtnId=101,
        PricFctr=1,
        DaysToSttlm=1,
        SrsTpNm="SEM CORRECAO",
        PrtcnFlg="true",
        AutomtcExrcInd="false",
        SpcfctnCd="A1MDE       DRN 315,00",
    ),
    _row(
        TckrSymb="GOLDA232",
        Asst="GOLD11",
        AsstDesc="GOLD",
        SgmtNm="EQUITY CALL",
        MktNm="EQUITY-DERIVATE",
        SctyCtgyNm="OPTION ON EQUITIES",
        XprtnDt="2027-01-15T20:59:59",
        TradgStartDt="2026-09-01T00:00:00",
        TradgEndDt="2027-01-15T20:59:59",
        ISIN="BRGOLD9A00S1",
        CFICd="OCEMPS",
        OptnTp="Call",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DlvryTpNm="FINANCIAL",
        ExrcPric=23.25,
        OptnStyle="EURO",
        PrmUpfrntInd="true",
        DstrbtnId=100,
        PricFctr=1,
        DaysToSttlm=1,
        SrsTpNm="SEM CORRECAO",
        PrtcnFlg="false",
        AutomtcExrcInd="false",
        SpcfctnCd="GOLDE       CI   23,25",
    ),
    _row(
        TckrSymb="IBBRL150",
        Asst="IBBR11",
        AsstDesc="IBBR",
        SgmtNm="EQUITY CALL",
        MktNm="EQUITY-DERIVATE",
        SctyCtgyNm="OPTION ON INDEX",
        XprtnDt="2026-12-18T00:00:00",
        TradgStartDt="2026-09-21T00:00:00",
        TradgEndDt="2026-12-18T00:00:00",
        ISIN="BRIBBR9L01E5",
        CFICd="OCEICS",
        OptnTp="Call",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DlvryTpNm="FINANCIAL",
        ExrcPric=1500,
        OptnStyle="EURO",
        PrmUpfrntInd="true",
        DstrbtnId=101,
        PricFctr=1,
        DaysToSttlm=1,
        SrsTpNm="OPCOES EM PONTOS DE INDICES",
        PrtcnFlg="true",
        AutomtcExrcInd="false",
        SpcfctnCd="IBBRE       IBB  1.500",
    ),
    _row(
        TckrSymb="IBOVX169W2E",
        Asst="IBOV",
        SgmtNm="EQUITY-CASH",
        MktNm="OPTIONS EXERCISE (PUT)",
        TradgStartDt="2026-10-29T00:00:00",
        TradgEndDt="2026-12-09T00:00:00",
        ISIN="BRIBOV9X1HR1",
        DaysToSttlm=0,
    ),
    _row(
        TckrSymb="AALR12",
        Asst="AALR",
        AsstDesc="ALLIAR      ON  P   NM",
        SgmtNm="CASH",
        MktNm="EQUITY-CASH",
        SctyCtgyNm="SHARES",
        TradgStartDt=_NO_END,
        TradgEndDt=_NO_END,
        ISIN="BRAALRA01OR7",
        CFICd="ESVUFR",
        AllcnRndLot=1,
        TradgCcy="BRL",
        DstrbtnId=100,
        PricFctr=1,
        DaysToSttlm=2,
        SpcfctnCd="ON  P   NM",
        CrpnNm="ALLIANÇA SAÚDE E PARTICIPAÇÕES S.A.",
        CorpActnStartDt=_NO_END,
        CtdyTrtmntTpNm="FUNGIBLE",
        MktCptlstn=152359482,
        CorpGovnLvlNm="NOVO MERCADO",
    ),
]
_PAGE_ONE_JSON = json.dumps(_PAGE_ONE)
_PAGE_TWO_JSON = json.dumps(_PAGE_TWO)


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_pages: dict[int, str],
) -> list[str]:
    """Serve ``dict_pages`` by page number and an empty page after them.

    The rows are written as raw JSON text so a decimal such as ``23.25`` reaches the reader as
    the source's own text, exactly as the real response does.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    dict_pages : dict of {int: str}
        JSON text of each page's rows, keyed by the 1-indexed page number.

    Returns
    -------
    list of str
        The URLs requested, in order, filled as the reader runs.
    """
    list_urls: list[str] = []
    str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])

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
    """Every excerpt row names a value for each of the 31 header positions."""
    assert len(_COLUMNS) == 31
    assert {len(list_row) for list_row in _PAGE_ONE + _PAGE_TWO} == {31}


def test_reader_is_paginated_and_sorted_by_the_unique_ticker() -> None:
    """The table spans many pages, so the URL asks for the unique ticker order."""
    str_url = BdiInstrumentsEquitiesReader(_DATE).build_url(2)

    assert str_url.endswith("/InstrumentsEquities/2026-12-09/2026-12-09/2/1000?sort=TckrSymb")
    assert BdiInstrumentsEquitiesReader.int_max_pages is None


def test_read_follows_the_pages_until_the_first_empty_one(patch_download: list[str]) -> None:
    """Two pages of rows are joined, and the empty third page ends the read."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read()

    assert len(df_out) == 10
    assert [str_url.split("?")[0].rsplit("/", 2)[1] for str_url in patch_download] == [
        "1",
        "2",
        "3",
    ]


@pytest.mark.usefixtures("patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The 31 source columns arrive typed as declared, in the source order."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read()

    assert list(df_out.columns[:31]) == list(BDI_INSTRUMENTS_EQUITIES.tuple_required)
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 9)
    for str_col in ("ALLCN_RND_LOT", "DSTRBTN_ID", "DAYS_TO_STTLM"):
        assert str(df_out[str_col].dtype) == "Int64", str_col
    for str_col in ("EXRC_PRIC", "PRIC_FCTR", "MKT_CPTLSTN"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.mark.usefixtures("patch_download")
def test_values_are_exact_not_approximate() -> None:
    """Decimals equal the source text, whole numbers included."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["GOLDA232", "EXRC_PRIC"] == Decimal("23.25")
    assert df_out.loc["IBBRL150", "EXRC_PRIC"] == Decimal("1500")
    assert df_out.loc["PETR4", "MKT_CPTLSTN"] == Decimal("5446501379")
    assert df_out.loc["PETR4", "PRIC_FCTR"] == Decimal("1")
    assert df_out.loc["A1MDA315", "ALLCN_RND_LOT"] == 10


@pytest.mark.usefixtures("patch_download")
def test_dates_drop_the_time_and_keep_the_no_end_sentinel() -> None:
    """An option expires at ``T20:59:59``; the date is the day, and ``9999-12-31`` is kept."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["A1MDA315", "XPRTN_DT"] == date(2027, 1, 15)
    assert df_out.loc["A1MDA315", "TRADG_END_DT"] == date(2027, 1, 15)
    assert df_out.loc["PETR4", "TRADG_END_DT"] == date(9999, 12, 31)
    assert df_out.loc["003H11", "CORP_ACTN_START_DT"] == date(9999, 12, 31)


@pytest.mark.usefixtures("patch_download")
def test_missing_values_stay_missing() -> None:
    """A cash share has no option terms: they stay missing, never zero."""
    ser_row = BdiInstrumentsEquitiesReader(_DATE).read().set_index("TCKR_SYMB").loc["PETR4"]

    for str_col in ("OPTN_TP", "EXRC_PRIC", "OPTN_STYLE", "XPRTN_DT", "SRS_TP_NM", "PRTCN_FLG"):
        assert pd.isna(ser_row[str_col]), str_col


@pytest.mark.usefixtures("patch_download")
def test_text_is_kept_as_sent() -> None:
    """Padding, accents and the lowercase flags reach the frame untouched."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")

    assert df_out.loc["PETR4", "ASST_DESC"] == "PETROBRAS   PN  ED  N2"
    assert df_out.loc["AALR12", "CRPN_NM"] == "ALLIANÇA SAÚDE E PARTICIPAÇÕES S.A."
    assert df_out.loc["A1MDA315", "PRM_UPFRNT_IND"] == "true"
    assert df_out.loc["GOLDA232", "PRTCN_FLG"] == "false"
    assert df_out.loc["IBBRL150", "SRS_TP_NM"] == "OPCOES EM PONTOS DE INDICES"
    assert df_out.loc["AALR12", "CORP_GOVN_LVL_NM"] == "NOVO MERCADO"


@pytest.mark.usefixtures("patch_download")
def test_a_row_with_only_leading_fields_keeps_them() -> None:
    """An option-exercise line carries a ticker, ISIN and settlement days, nothing else."""
    ser_row = BdiInstrumentsEquitiesReader(_DATE).read().set_index("TCKR_SYMB").loc["IBOVX169W2E"]

    assert ser_row["ISIN"] == "BRIBOV9X1HR1"
    assert ser_row["DAYS_TO_STTLM"] == 0
    assert pd.isna(ser_row["TRADG_CCY"])


@pytest.mark.usefixtures("patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read()
    set_provenance = set(BDI_INSTRUMENTS_EQUITIES.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiInstrumentsEquitiesReader.dict_dtypes)
        | set(BdiInstrumentsEquitiesReader.list_date_cols)
        | set(BdiInstrumentsEquitiesReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday, or a session B3 did not publish, returns no rows and honours the contract."""
    _install_download(monkeypatch, dict_pages={})

    df_out = BdiInstrumentsEquitiesReader(date(2026, 11, 20)).read()

    assert df_out.empty
    assert list(df_out.columns[:31]) == list(BDI_INSTRUMENTS_EQUITIES.tuple_required)


@pytest.mark.usefixtures("patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the first page's URL."""
    df_out = BdiInstrumentsEquitiesReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_instruments_equities").all()
    assert (
        df_out["url"]
        .iloc[0]
        .endswith("/InstrumentsEquities/2026-12-09/2026-12-09/1/1000?sort=TckrSymb")
    )


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiInstrumentsEquitiesReader is BdiInstrumentsEquitiesReader
    assert "BdiInstrumentsEquitiesReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiInstrumentsEquitiesReader")
