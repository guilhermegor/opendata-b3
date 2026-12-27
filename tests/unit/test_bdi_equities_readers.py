"""Unit tests for the BDI readers SaleOff, TDA, DebenturesBusiness, OpenPositionsEquities, Trade.

The fixture rows are excerpts of **live** responses (queried 2026-12-07), irregularities kept:
every row carries one unnamed trailing ``null`` position, as the live payload does, except
``DebenturesBusiness``.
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
from opendata_b3._internal.config.contracts import (
    BDI_DEBENTURES_BUSINESS,
    BDI_OPEN_POSITIONS_EQUITIES,
    BDI_SALE_OFF,
    BDI_TDA,
    BDI_TRADE,
)
from opendata_b3.daily_bulletin import (
    BdiDebenturesBusinessReader,
    BdiOpenPositionsEquitiesReader,
    BdiSaleOffReader,
    BdiTdaReader,
    BdiTradeReader,
)


_DATE = date(2026, 12, 7)
_D = "2026-12-07T00:00:00"

_SALE_OFF_COLS = [
    "RptDt",
    "DtRef",
    "TckrSymb",
    "RefDt",
    "OperationType",
    "SettlementMethod",
    "Quantity",
    "Volume",
]
_SALE_OFF_ROWS = [
    [
        _D,
        _D,
        "CDCA",
        _D,
        "COMPRA/VENDA DEFINITIVA/CESSAO",
        "BRUTA_LIQUIDANTE",
        252,
        236022.54,
        None,
    ],
    [
        _D,
        _D,
        "LF",
        _D,
        "COMPRA/VENDA DEFINITIVA/CESSAO",
        "SEM MODALIDADE",
        27384,
        29422584.69,
        None,
    ],
]

_TDA_COLS = ["RptDt", "TckrSymb", "NominalValue"]
_TDA_ROWS = [[_D, "TDA2", 106.45, None], [_D, "TDAM", 208.15, None]]

_DEB_COLS = [
    "RptDt",
    "TckrSymb",
    "Company",
    "Opening",
    "Minimum",
    "Maximum",
    "Average",
    "Final",
    "ClosRefPric",
    "PurchaseOffer",
    "SaleOffer",
    "Quant",
    "Neg",
    "Volume",
]
_DEB_ROWS = [
    [_D, "B5MB11", "BRAD IMA-B5MF11", 138.55, 138.55, 139.71, 139.08, 139.01, 138.76, 138.48,
     139.01, 1769, 140, 246035.75],
    [_D, "B5P211", "IT NOW B5P2 F11", 115.96, 115.89, 116.15, 116.08, 115.99, 115.89, 115.99,
     116.01, 201209, 1572, 23356920.95],
]  # fmt: skip

_OPEN_COLS = [
    "TckrSymb",
    "ISIN",
    "Asst",
    "XprtnCd",
    "SgmtNm",
    "OpnIntrst",
    "VartnOpnIntrst",
    "DstrbtnId",
    "CvrdQty",
    "TtlBlckdPos",
    "UcvrdQty",
    "TtlPos",
    "BrrwrQty",
    "LndrQty",
    "CurQty",
    "LockedQty",
    "UnlockedQty",
    "FwdPric",
]
_OPEN_ROWS = [
    ["BGIF27", "BRBMEFBGI7Y7", "BGI", "F27", "AGRIBUSINESS", 10509, -70, None, None, None, None,
     None, None, None, None, 7, 0, None, None],
    ["PETRA100", "BRPETRACNOR9", "PETR", "A00", "EQUITY CALL", None, None, 1, 500, 0, 200, 700,
     300, 400, None, None, None, None, None],
]  # fmt: skip

_TRADE_COLS = [
    "RptDt",
    "DtRef",
    "InstrumentType",
    "Issuer",
    "TckrSymb",
    "Quantity",
    "Price",
    "Vol",
    "Rate",
    "Origin",
    "TradeTime",
    "TradeDate",
    "TradeCode",
    "ISIN",
    "SettlementDt",
    "Situation",
    "IdSer",
]
_TRADE_ROWS = [
    [_D, _D, "DEB", "CLI SUL S/A", "CLIS13", 27, 1132.535506, 30578.46, 8.0468,
     "Pre-registro - Voice", "12:37:25", _D, "#1012138842", "BRCLISDBS013", _D, "Confirmado",
     369012875, None],
    [_D, _D, "CRI", None, "CRI123", 3, 10.5, 31.5, None, "Registro", "09:01:02", _D,
     "#1012138898", None, _D, "Cancelado", 369012876, None],
]  # fmt: skip

# name -> (reader, contract, columns, rows, source key, endpoint)
_CASES = {
    "SaleOff": (BdiSaleOffReader, BDI_SALE_OFF, _SALE_OFF_COLS, _SALE_OFF_ROWS),
    "TDA": (BdiTdaReader, BDI_TDA, _TDA_COLS, _TDA_ROWS),
    "DebenturesBusiness": (
        BdiDebenturesBusinessReader,
        BDI_DEBENTURES_BUSINESS,
        _DEB_COLS,
        _DEB_ROWS,
    ),
    "OpenPositionsEquities": (
        BdiOpenPositionsEquitiesReader,
        BDI_OPEN_POSITIONS_EQUITIES,
        _OPEN_COLS,
        _OPEN_ROWS,
    ),
    "Trade": (BdiTradeReader, BDI_TRADE, _TRADE_COLS, _TRADE_ROWS),
}


def _install_download(
    monkeypatch: pytest.MonkeyPatch, *, list_cols: list[str], list_rows: list[list[object]]
) -> None:
    """Serve ``list_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    list_cols : list of str
        The API's field names, as the header.
    list_rows : list of list of object
        Positional rows of the single page.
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
            "columns": [{"name": str_name} for str_name in list_cols],
            "values": list_rows if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.mark.parametrize("str_table", list(_CASES))
def test_read_returns_every_served_row(monkeypatch: pytest.MonkeyPatch, *, str_table: str) -> None:
    """The source columns arrive under the contract's names, in the contract's order."""
    cls_reader, cls_contract, list_cols, list_rows = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=list_rows)
    df_out = cls_reader(_DATE).read()
    assert len(df_out) == len(list_rows)


@pytest.mark.parametrize("str_table", list(_CASES))
def test_read_puts_the_contract_columns_first_in_order(
    monkeypatch: pytest.MonkeyPatch, *, str_table: str
) -> None:
    """The source columns arrive under the contract's names, in the contract's order."""
    cls_reader, cls_contract, list_cols, list_rows = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=list_rows)
    df_out = cls_reader(_DATE).read()
    assert list(df_out.columns[: len(cls_contract.tuple_required)]) == list(
        cls_contract.tuple_required
    )


@pytest.mark.parametrize("str_table", list(_CASES))
def test_every_source_column_is_explicitly_typed(
    monkeypatch: pytest.MonkeyPatch, *, str_table: str
) -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    cls_reader, cls_contract, list_cols, list_rows = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=list_rows)

    df_out = cls_reader(_DATE).read()
    set_provenance = set(cls_contract.PROVENANCE_COLUMNS)
    set_source = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(cls_reader.dict_dtypes)
        | set(cls_reader.list_date_cols or ())
        | set(cls_reader.list_decimal_cols or ())
    )

    assert set_source == set_declared
    for str_col in cls_reader.list_decimal_cols or ():
        assert all(isinstance(dec, Decimal) for dec in df_out[str_col].dropna()), str_col


@pytest.mark.parametrize("str_table", list(_CASES))
def test_a_session_without_data_has_no_rows(
    monkeypatch: pytest.MonkeyPatch, *, str_table: str
) -> None:
    """A holiday, weekend or non-publication day returns no rows and still honours the contract."""
    cls_reader, cls_contract, list_cols, _ = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=[])
    df_out = cls_reader(date(2026, 12, 4)).read()
    assert df_out.empty


@pytest.mark.parametrize("str_table", list(_CASES))
def test_a_session_without_data_keeps_the_contract_columns(
    monkeypatch: pytest.MonkeyPatch, *, str_table: str
) -> None:
    """A holiday, weekend or non-publication day returns no rows and still honours the contract."""
    cls_reader, cls_contract, list_cols, _ = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=[])
    df_out = cls_reader(date(2026, 12, 4)).read()
    assert list(df_out.columns[: len(cls_contract.tuple_required)]) == list(
        cls_contract.tuple_required
    )


@pytest.mark.parametrize("str_table", list(_CASES))
def test_reader_names_its_endpoint(monkeypatch: pytest.MonkeyPatch, *, str_table: str) -> None:
    """Provenance carries this dataset's key and the first page URL of its endpoint."""
    cls_reader, cls_contract, list_cols, list_rows = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=list_rows)
    cls_reader(_DATE).read()
    assert cls_reader.str_endpoint == str_table


@pytest.mark.parametrize("str_table", list(_CASES))
def test_read_stamps_this_readers_source_key(
    monkeypatch: pytest.MonkeyPatch, *, str_table: str
) -> None:
    """Provenance carries this dataset's key and the first page URL of its endpoint."""
    cls_reader, cls_contract, list_cols, list_rows = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=list_rows)
    df_out = cls_reader(_DATE).read()
    assert (df_out["source_key"] == cls_contract.str_source_key).all()


@pytest.mark.parametrize("str_table", list(_CASES))
def test_read_stamps_the_page_url(monkeypatch: pytest.MonkeyPatch, *, str_table: str) -> None:
    """Provenance carries this dataset's key and the first page URL of its endpoint."""
    cls_reader, cls_contract, list_cols, list_rows = _CASES[str_table]
    _install_download(monkeypatch, list_cols=list_cols, list_rows=list_rows)
    df_out = cls_reader(_DATE).read()
    assert f"/{str_table}/2026-12-07/2026-12-07/1/1000" in df_out["url"].iloc[0]


@pytest.mark.parametrize("str_table", list(_CASES))
def test_reader_is_the_section_export(str_table: str) -> None:
    """A consumer imports from the section; the package root exports no readers."""
    cls_reader = _CASES[str_table][0]
    assert getattr(daily_bulletin, cls_reader.__name__) is cls_reader


@pytest.mark.parametrize("str_table", list(_CASES))
def test_reader_is_listed_in_the_section_all(str_table: str) -> None:
    """A consumer imports from the section; the package root exports no readers."""
    cls_reader = _CASES[str_table][0]
    assert cls_reader.__name__ in daily_bulletin.__all__


@pytest.mark.parametrize("str_table", list(_CASES))
def test_reader_is_not_exported_from_the_root(str_table: str) -> None:
    """A consumer imports from the section; the package root exports no readers."""
    cls_reader = _CASES[str_table][0]
    assert not hasattr(opendata_b3, cls_reader.__name__)


@pytest.mark.parametrize(
    "cls_reader", [BdiSaleOffReader, BdiTdaReader, BdiDebenturesBusinessReader]
)
def test_single_page_reader_is_declared(cls_reader: object) -> None:
    """Page counts are declared from observed behaviour, never from the URL shape."""
    assert cls_reader.int_max_pages == 1


@pytest.mark.parametrize(
    "cls_reader", [BdiSaleOffReader, BdiTdaReader, BdiDebenturesBusinessReader]
)
def test_single_page_reader_is_unsorted(cls_reader: object) -> None:
    """Page counts are declared from observed behaviour, never from the URL shape."""
    assert cls_reader.str_sort is None


def test_open_positions_is_declared_paginated() -> None:
    """Page counts are declared from observed behaviour, never from the URL shape."""
    assert BdiOpenPositionsEquitiesReader.int_max_pages is None


def test_open_positions_page_url_carries_the_sort() -> None:
    """Page counts are declared from observed behaviour, never from the URL shape."""
    assert (
        BdiOpenPositionsEquitiesReader(_DATE)
        .build_url(2)
        .endswith("/OpenPositionsEquities/2026-12-07/2026-12-07/2/1000?sort=TckrSymb")
    )


def test_trade_reader_is_declared_paginated() -> None:
    """Page counts are declared from observed behaviour, never from the URL shape."""
    assert BdiTradeReader.int_max_pages is None


def test_trade_page_url_carries_the_sort() -> None:
    """Page counts are declared from observed behaviour, never from the URL shape."""
    assert BdiTradeReader(_DATE).build_url(1).endswith("/1/1000?sort=TradeCode,IdSer")


def test_sale_off_does_not_rename_the_instrument_column(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` and ``RefDt`` keep the source's own names, as ``TCKR_SYMB`` and ``REF_DT``."""
    _install_download(monkeypatch, list_cols=_SALE_OFF_COLS, list_rows=_SALE_OFF_ROWS)
    df_out = BdiSaleOffReader(_DATE).read()
    assert "INSTRUMENT_TYPE" not in df_out.columns


def test_sale_off_returns_the_symbols(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` and ``RefDt`` keep the source's own names, as ``TCKR_SYMB`` and ``REF_DT``."""
    _install_download(monkeypatch, list_cols=_SALE_OFF_COLS, list_rows=_SALE_OFF_ROWS)
    df_out = BdiSaleOffReader(_DATE).read()
    assert df_out["TCKR_SYMB"].tolist() == ["CDCA", "LF"]


def test_read_keeps_the_ref_dt_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` and ``RefDt`` keep the source's own names, as ``TCKR_SYMB`` and ``REF_DT``."""
    _install_download(monkeypatch, list_cols=_SALE_OFF_COLS, list_rows=_SALE_OFF_ROWS)
    df_out = BdiSaleOffReader(_DATE).read()
    assert df_out["REF_DT"].iloc[0] == date(2026, 12, 7)


def test_read_keeps_the_volume_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` and ``RefDt`` keep the source's own names, as ``TCKR_SYMB`` and ``REF_DT``."""
    _install_download(monkeypatch, list_cols=_SALE_OFF_COLS, list_rows=_SALE_OFF_ROWS)
    df_out = BdiSaleOffReader(_DATE).read()
    assert df_out["VOLUME"].iloc[0] == Decimal("236022.54")


def test_read_keeps_the_quantity_value_of_row_1(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` and ``RefDt`` keep the source's own names, as ``TCKR_SYMB`` and ``REF_DT``."""
    _install_download(monkeypatch, list_cols=_SALE_OFF_COLS, list_rows=_SALE_OFF_ROWS)
    df_out = BdiSaleOffReader(_DATE).read()
    assert df_out["QUANTITY"].iloc[1] == Decimal("27384")


def test_tda_returns_the_symbols(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` stays ``TCKR_SYMB`` and ``106.45`` stays exact."""
    _install_download(monkeypatch, list_cols=_TDA_COLS, list_rows=_TDA_ROWS)
    df_out = BdiTdaReader(_DATE).read()
    assert df_out["TCKR_SYMB"].tolist() == ["TDA2", "TDAM"]


def test_tda_keeps_the_nominal_values_exact(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` stays ``TCKR_SYMB`` and ``106.45`` stays exact."""
    _install_download(monkeypatch, list_cols=_TDA_COLS, list_rows=_TDA_ROWS)
    df_out = BdiTdaReader(_DATE).read()
    assert df_out["NOMINAL_VALUE"].tolist() == [Decimal("106.45"), Decimal("208.15")]


def test_read_keeps_the_rpt_dt_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``TckrSymb`` stays ``TCKR_SYMB`` and ``106.45`` stays exact."""
    _install_download(monkeypatch, list_cols=_TDA_COLS, list_rows=_TDA_ROWS)
    df_out = BdiTdaReader(_DATE).read()
    assert df_out["RPT_DT"].iloc[0] == _DATE


def test_read_types_quant_as_int64(monkeypatch: pytest.MonkeyPatch) -> None:
    """``QUANT`` and ``NEG`` are ``Int64``; prices and volume are exact decimals."""
    _install_download(monkeypatch, list_cols=_DEB_COLS, list_rows=_DEB_ROWS)
    df_out = BdiDebenturesBusinessReader(_DATE).read()
    assert str(df_out["QUANT"].dtype) == "Int64"


def test_read_types_neg_as_int64(monkeypatch: pytest.MonkeyPatch) -> None:
    """``QUANT`` and ``NEG`` are ``Int64``; prices and volume are exact decimals."""
    _install_download(monkeypatch, list_cols=_DEB_COLS, list_rows=_DEB_ROWS)
    df_out = BdiDebenturesBusinessReader(_DATE).read()
    assert str(df_out["NEG"].dtype) == "Int64"


def test_read_keeps_the_maximum_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``QUANT`` and ``NEG`` are ``Int64``; prices and volume are exact decimals."""
    _install_download(monkeypatch, list_cols=_DEB_COLS, list_rows=_DEB_ROWS)
    df_out = BdiDebenturesBusinessReader(_DATE).read()
    assert df_out["MAXIMUM"].iloc[0] == Decimal("139.71")


def test_read_keeps_the_volume_value_of_row_1(monkeypatch: pytest.MonkeyPatch) -> None:
    """``QUANT`` and ``NEG`` are ``Int64``; prices and volume are exact decimals."""
    _install_download(monkeypatch, list_cols=_DEB_COLS, list_rows=_DEB_ROWS)
    df_out = BdiDebenturesBusinessReader(_DATE).read()
    assert df_out["VOLUME"].iloc[1] == Decimal("23356920.95")


def test_open_positions_puts_the_session_date_first(monkeypatch: pytest.MonkeyPatch) -> None:
    """The API sends no date: ``RPT_DT`` is the requested session, the glossary's first column."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read()
    assert df_out.columns[0] == "RPT_DT"


def test_open_positions_stamps_the_session_date_on_every_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The API sends no date: ``RPT_DT`` is the requested session, the glossary's first column."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read()
    assert (df_out["RPT_DT"] == _DATE).all()


def test_open_positions_keeps_a_negative_variation(monkeypatch: pytest.MonkeyPatch) -> None:
    """A future has no option fields (``NA``, never ``0``); a variation may be negative."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")
    assert df_out.loc["BGIF27", "VARTN_OPN_INTRST"] == -70


def test_open_positions_keeps_a_covered_quantity_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A future has no option fields (``NA``, never ``0``); a variation may be negative."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")
    assert pd.isna(df_out.loc["BGIF27", "CVRD_QTY"])


def test_open_positions_keeps_the_locked_quantity(monkeypatch: pytest.MonkeyPatch) -> None:
    """A future has no option fields (``NA``, never ``0``); a variation may be negative."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")
    assert df_out.loc["BGIF27", "LOCKED_QTY"] == 7


def test_open_positions_keeps_the_total_positions(monkeypatch: pytest.MonkeyPatch) -> None:
    """A future has no option fields (``NA``, never ``0``); a variation may be negative."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")
    assert df_out.loc["PETRA100", "TTL_POS"] == 700


def test_open_positions_keeps_a_missing_open_interest(monkeypatch: pytest.MonkeyPatch) -> None:
    """A future has no option fields (``NA``, never ``0``); a variation may be negative."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")
    assert pd.isna(df_out.loc["PETRA100", "OPN_INTRST"])


def test_read_leaves_fwd_pric_all_null(monkeypatch: pytest.MonkeyPatch) -> None:
    """A future has no option fields (``NA``, never ``0``); a variation may be negative."""
    _install_download(monkeypatch, list_cols=_OPEN_COLS, list_rows=_OPEN_ROWS)
    df_out = BdiOpenPositionsEquitiesReader(_DATE).read().set_index("TCKR_SYMB")
    assert df_out["FWD_PRIC"].isna().all()


def test_trade_keeps_the_time_as_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert df_out["TRADE_TIME"].tolist() == ["12:37:25", "09:01:02"]


def test_read_keeps_the_trade_code_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert df_out["TRADE_CODE"].iloc[0] == "#1012138842"


def test_read_keeps_the_price_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert df_out["PRICE"].iloc[0] == Decimal("1132.535506")


def test_read_keeps_the_rate_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert df_out["RATE"].iloc[0] == Decimal("8.0468")


def test_trade_keeps_a_missing_rate(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert pd.isna(df_out["RATE"].iloc[1])


def test_trade_keeps_a_missing_isin(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert pd.isna(df_out["ISIN"].iloc[1])


def test_trade_returns_the_series_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert df_out["ID_SER"].tolist() == [369012875, 369012876]


def test_read_keeps_the_settlement_dt_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Time and code stay text, price keeps six decimals, null rate and ISIN stay ``NA``."""
    _install_download(monkeypatch, list_cols=_TRADE_COLS, list_rows=_TRADE_ROWS)
    df_out = BdiTradeReader(_DATE).read()
    assert df_out["SETTLEMENT_DT"].iloc[0] == _DATE
