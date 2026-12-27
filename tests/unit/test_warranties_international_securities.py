"""Unit tests for the international securities collateral reader (offline, fake downloads).

Every row is copied from the sheet ``Títulos Internacionais`` of the file downloaded on
2026-12-26.
"""

from __future__ import annotations

from datetime import date, datetime
import io
from pathlib import Path

from _downloads import run_all, serve_downloads, zip_bytes
import openpyxl
import pandas as pd
import pytest

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.warranties import WarrantiesInternationalSecuritiesReader


_HEADER = [
    "Identificador do Instrumento",
    "Tipo TituloInternacional",
    "Código Titulo",
    "ISIN",
    "Cusip",
    "Data de Vencimento",
    "Próximo Pagamento de Coupon",
]
_NOTE = "US TREASURY NOTES"
_ROWS = [
    [219773, "US TREASURY BILLS", "INTERNATIONAL BONDS Bill 20261222", "US912797WG82",
     "912797WG8", datetime(2026, 12, 22, 12, 0), None],
    [99233, _NOTE, "INTERNATIONAL BONDS Note 20261231", "US91282CDQ15", "91282CDQ1",
     datetime(2026, 12, 31, 12, 0), datetime(2026, 12, 31, 12, 0)],
    [104694, _NOTE, "INTERNATIONAL BONDS Note 20261231", "US912828YX25", "912828YX2",
     datetime(2026, 12, 31, 12, 0), datetime(2026, 12, 31, 12, 0)],
    [182118, _NOTE, "INTERNATIONAL BONDS Note 20270615", "US91282CKV27", "91282CKV2",
     datetime(2027, 6, 15, 12, 0), datetime(2026, 12, 15, 12, 0)],
    [210378, "GERMANY TREASURY BONDS", "INTERNATIONAL BONDS DBR 0.5 02/15/28 20280215",
     "DE0001102440", "AQ5846490", datetime(2028, 2, 15, 5, 52, 22), None],
    [8941, "ADR - PETR4 BZ", "PETR4 BZ", "US71654V1017", "71654V101", None, None],
    [189972, "US STOCK - GOOGL", "GOOGL", "US02079K1079", "02079K305", None, None],
]  # fmt: skip


def _international_book(rows: list[list[object]]) -> bytes:
    """Build the workbook of international securities.

    Parameters
    ----------
    rows : list of list of object
        Data rows.

    Returns
    -------
    bytes
        The XLSX file.
    """
    cls_wb = openpyxl.Workbook()
    cls_ws = cls_wb.active
    cls_ws.title = "Títulos Internacionais"
    run_all(map(cls_ws.append, [_HEADER, *rows]))
    cls_wb.create_sheet("Títulos Públicos Federais").append(["ID"])
    cls_buffer = io.BytesIO()
    cls_wb.save(cls_buffer)
    return cls_buffer.getvalue()


def _serve(
    monkeypatch: pytest.MonkeyPatch,
    *,
    rows: list[list[object]],
    str_page: str | None = None,
    tuple_other: tuple[str, ...] = (),
) -> None:
    str_link = '<a href="../x/t.zip">Títulos Nacionais e Títulos soberanos Internacionais</a>'
    bytes_page = (str_link if str_page is None else str_page).encode("utf-8")
    dict_members = {"book.xlsx": _international_book(rows), **dict.fromkeys(tuple_other, b"")}
    bytes_zip = zip_bytes(dict_members)
    serve_downloads(
        monkeypatch,
        fn_answer=lambda str_url: bytes_zip if str_url.endswith(".zip") else bytes_page,
    )


def _read(monkeypatch: pytest.MonkeyPatch, *, rows: list[list[object]] = _ROWS) -> pd.DataFrame:
    _serve(monkeypatch, rows=rows)
    return WarrantiesInternationalSecuritiesReader().read()


@pytest.fixture
def df_out_columns_and_every_row_kept(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    All rows come back, under B3's header labels, though ``CODIGO_TITULO`` repeats.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return _read(monkeypatch)


def test_columns_and_every_row_kept_with_the_columns_in_order(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Columns and every row kept with the columns in order."""
    df_out = df_out_columns_and_every_row_kept

    assert list(df_out.columns[:7]) == [
        "IDENTIFICADOR_DO_INSTRUMENTO",
        "TIPO_TITULO_INTERNACIONAL",
        "CODIGO_TITULO",
        "ISIN",
        "CUSIP",
        "DATA_DE_VENCIMENTO",
        "PROXIMO_PAGAMENTO_DE_COUPON",
    ]


def test_columns_and_every_row_kept_counting_out(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Columns and every row kept counting out."""
    df_out = df_out_columns_and_every_row_kept

    assert len(df_out) == len(_ROWS)


def test_columns_and_every_row_kept_with_codigo_titulo(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Columns and every row kept with codigo titulo."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["CODIGO_TITULO"].duplicated().sum() == 1


def test_columns_and_every_row_kept_with_the_source_key(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Columns and every row kept with the source key."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["source_key"].iloc[0] == "warranties_international_securities"


def test_identifiers_are_text_with_leading_zeros_with_the_cusip_values(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Identifiers are text with leading zeros with the cusip values."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["CUSIP"].tolist()[-1] == "02079K305"


def test_identifiers_are_text_with_with_the_identificador_do_instrumento_values(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Identifiers are text with with the identificador do instrumento values."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["IDENTIFICADOR_DO_INSTRUMENTO"].tolist()[0] == "219773"


def test_dates_are_cut_to_the_day_and_may_be_past_with_the_data_de_vencimento_values(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Dates are cut to the day and may be past with the data de vencimento values."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["DATA_DE_VENCIMENTO"].tolist()[4] == date(2028, 2, 15)


def test_dates_are_cut_to_the_day_and_may_be_past_with_the_data_de_vencimento_values_2(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Dates are cut to the day and may be past with the data de vencimento values 2."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["DATA_DE_VENCIMENTO"].tolist()[0] == date(2026, 12, 22)


def test_dates_are_cut_to_the_day_and_with_the_proximo_pagamento_de_coupon_values(
    df_out_columns_and_every_row_kept: pd.DataFrame,
) -> None:
    """Dates are cut to the day and with the proximo pagamento de coupon values."""
    df_out = df_out_columns_and_every_row_kept

    assert df_out["PROXIMO_PAGAMENTO_DE_COUPON"].tolist()[3] == date(2026, 12, 15)


@pytest.fixture
def df_stocks_adrs_and_us_stocks_have_no(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: the stock rows carry neither date.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_stocks, as arranged.
    """
    return _read(monkeypatch).iloc[-2:]


def test_adrs_and_us_stocks_have_no_maturity_with_data_de_vencimento(
    df_stocks_adrs_and_us_stocks_have_no: pd.DataFrame,
) -> None:
    """Adrs and us stocks have no maturity with data de vencimento."""
    df_stocks = df_stocks_adrs_and_us_stocks_have_no

    assert df_stocks["DATA_DE_VENCIMENTO"].isna().all()


def test_adrs_and_us_stocks_have_no_maturity_with_proximo_pagamento_de_coupon(
    df_stocks_adrs_and_us_stocks_have_no: pd.DataFrame,
) -> None:
    """Adrs and us stocks have no maturity with proximo pagamento de coupon."""
    df_stocks = df_stocks_adrs_and_us_stocks_have_no

    assert df_stocks["PROXIMO_PAGAMENTO_DE_COUPON"].isna().all()


def test_another_spreadsheet_in_the_zip_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader wants one ``.xlsx``, so an extra file loses nothing."""
    _serve(monkeypatch, rows=_ROWS, tuple_other=("antigo.xls",))

    assert len(WarrantiesInternationalSecuritiesReader().read()) == len(_ROWS)


def test_link_missing_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page without the link fails the read."""
    _serve(monkeypatch, rows=_ROWS, str_page="<p>nada</p>")

    with pytest.raises(ContractError, match="expected one"):
        WarrantiesInternationalSecuritiesReader().read()


def test_blank_isin_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A row without ISIN is broken."""
    list_row = [*_ROWS[0]]
    list_row[3] = None

    with pytest.raises(ContractError, match="ISIN is blank"):
        _read(monkeypatch, rows=[list_row])


def test_a_date_that_is_not_a_date_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """Free text in a date column is refused, naming B3's column."""
    list_row = [*_ROWS[0]]
    list_row[5] = "amanhã"

    with pytest.raises(ContractError, match="Data de Vencimento"):
        _read(monkeypatch, rows=[list_row])


def test_a_whitespace_only_date_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """A cell of spaces is a blank cell, not a broken date."""
    list_row = [*_ROWS[0]]
    list_row[5] = "   "

    assert _read(monkeypatch, rows=[list_row])["DATA_DE_VENCIMENTO"].isna().all()


@pytest.fixture
def list_names_raw_files_carry_the_source_key(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> list:
    """Arrange this case: page, ZIP and workbook folder are named after the reader.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    list
        list_names, as arranged.
    """
    _serve(monkeypatch, rows=_ROWS)
    WarrantiesInternationalSecuritiesReader(path_raw=tmp_path).read()
    return [p.name for p in tmp_path.iterdir() if p.name != "book.xlsx"]


def test_raw_files_carry_the_source_key_with_3_rows(
    list_names_raw_files_carry_the_source_key: list,
) -> None:
    """Raw files carry the source key with 3 rows."""
    list_names = list_names_raw_files_carry_the_source_key

    assert len(list_names) == 3


def test_raw_files_carry_the_source_key_with_all_name_startswith_warranties(
    list_names_raw_files_carry_the_source_key: list,
) -> None:
    """Raw files carry the source key with all name startswith warranties."""
    list_names = list_names_raw_files_carry_the_source_key

    assert all(name.startswith("warranties_international_securities_") for name in list_names)
