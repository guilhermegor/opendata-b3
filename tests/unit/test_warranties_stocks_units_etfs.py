"""Unit tests for the collateral acceptance limits reader (offline, fake downloads).

Every row, sheet name and file name is copied from the ZIP downloaded on 2026-12-26.
"""

from __future__ import annotations

from datetime import date
from functools import partial
import io
from pathlib import Path

from _fakes import run_all, zip_bytes
import openpyxl
import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.warranties import WarrantiesStocksUnitsEtfsReader
from opendata_b3.warranties.warranties_stocks_units_etfs import (
    normalize_sheet,
    parse_reference_month,
)


_STEM = "Limites de Ações, BDRs, Units, ETFs, ADRs, FIIs e Debêntures_"
_NOV = f"{_STEM}Novembro_2026.xlsx"
_DEC = f"{_STEM}Dezembro_2026.xlsx"
_STOCKS, _ADR, _DEB = "Ações, BDRs, ETFs, FIIs e Units", "ADR", "DEB"
_SHEETS = {
    _NOV: {
        _STOCKS: [["03BKETF11", "BR03BKCTF019", 209000]],
        _ADR: [["PETR4 BZ", "US71654V1017", 21398000]],
        _DEB: [["KLBNA2", "BRKLBNDBS004", 5000]],
    },
    _DEC: {
        _STOCKS: [["03BKETF11", "BR03BKCTF019", 342500]],
        _ADR: [["PETR4 BZ", "US71654V1017", 23975000]],
        _DEB: [["KLBNA2", "BRKLBNDBS004", 5000]],
    },
}


def _add_sheet(tuple_sheet: tuple[str, list[list[object]]], *, cls_wb: openpyxl.Workbook) -> None:
    """Add one sheet of limits to the workbook.

    Parameters
    ----------
    tuple_sheet : tuple of (str, list of list of object)
        Sheet name and data rows.
    cls_wb : openpyxl.Workbook
        Workbook receiving it.
    """
    cls_ws = cls_wb.create_sheet(tuple_sheet[0])
    run_all(map(cls_ws.append, [["Código", "ISIN", "Limite (quantidade)"], *tuple_sheet[1]]))


def _limits_book(dict_sheets: dict[str, list[list[object]]]) -> bytes:
    """Build one workbook of limits.

    Parameters
    ----------
    dict_sheets : dict[str, list[list[object]]]
        Sheet name to data rows.

    Returns
    -------
    bytes
        The XLSX file.
    """
    cls_wb = openpyxl.Workbook()
    cls_wb.remove(cls_wb.active)
    run_all(map(partial(_add_sheet, cls_wb=cls_wb), dict_sheets.items()))
    cls_buffer = io.BytesIO()
    cls_wb.save(cls_buffer)
    return cls_buffer.getvalue()


def _serve(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_books: dict[str, dict[str, list[list[object]]]],
    int_links: int = 1,
    tuple_other: tuple[str, ...] = (),
) -> None:
    str_link = '<a href="../x/l{}.zip">Faça o download da planilha de limites do mês atual</a>'
    bytes_page = "".join(str_link.format(idx) for idx in range(int_links)).encode("utf-8")
    dict_members = {
        **dict.fromkeys(tuple_other, b""),
        **{str_name: _limits_book(dict_sheets) for str_name, dict_sheets in dict_books.items()},
    }
    bytes_zip = zip_bytes(dict_members)
    serve(
        monkeypatch, fn_body=lambda str_url: bytes_zip if str_url.endswith(".zip") else bytes_page
    )


def _read(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_books: dict[str, dict[str, list[list[object]]]] = _SHEETS,
) -> pd.DataFrame:
    _serve(monkeypatch, dict_books=dict_books)
    return WarrantiesStocksUnitsEtfsReader().read()


@pytest.fixture
def df_out_both_months_and_all_sheets_with(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: six rows, the older month first, each saying its sheet and month.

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


def test_both_months_and_all_sheets_columns_are_in_the_expected_order(
    df_out_both_months_and_all_sheets_with: pd.DataFrame,
) -> None:
    """Both months and all sheets columns are in the expected order."""
    df_out = df_out_both_months_and_all_sheets_with
    assert list(df_out.columns[:5]) == [
        "CODIGO",
        "ISIN",
        "LIMITE_QUANTIDADE",
        "PLANILHA",
        "MES_REFERENCIA",
    ]


def test_both_months_and_all_sheets_with_their_labels_mes_referencia_is_date_2026_11_1_3(
    df_out_both_months_and_all_sheets_with: pd.DataFrame,
) -> None:
    """Both months and all sheets with their labels mes referencia is date 2026 11 1 3."""
    df_out = df_out_both_months_and_all_sheets_with
    assert df_out["MES_REFERENCIA"].tolist() == [date(2026, 11, 1)] * 3 + [date(2026, 12, 1)] * 3


def test_both_months_and_all_sheets_with_their_labels_planilha_is_stocks_adr_deb_2(
    df_out_both_months_and_all_sheets_with: pd.DataFrame,
) -> None:
    """Both months and all sheets with their labels planilha is stocks adr deb 2."""
    df_out = df_out_both_months_and_all_sheets_with
    assert df_out["PLANILHA"].tolist() == [_STOCKS, _ADR, _DEB] * 2


def test_both_months_and_all_sheets_with_their_labels_codigo_is_petr4_bz(
    df_out_both_months_and_all_sheets_with: pd.DataFrame,
) -> None:
    """Both months and all sheets with their labels codigo is petr4 bz."""
    df_out = df_out_both_months_and_all_sheets_with
    assert df_out["CODIGO"].tolist()[1] == "PETR4 BZ"


def test_both_months_and_all_sheets_limite_quantidade_is_typed_int64(
    df_out_both_months_and_all_sheets_with: pd.DataFrame,
) -> None:
    """Both months and all sheets limite quantidade is typed int64."""
    df_out = df_out_both_months_and_all_sheets_with
    assert df_out["LIMITE_QUANTIDADE"].dtype == "int64"


def test_both_months_and_all_sheets_with_their_limite_quantidade_is_6_values(
    df_out_both_months_and_all_sheets_with: pd.DataFrame,
) -> None:
    """Both months and all sheets with their limite quantidade is 6 values."""
    df_out = df_out_both_months_and_all_sheets_with
    assert df_out["LIMITE_QUANTIDADE"].tolist() == [209000, 21398000, 5000, 342500, 23975000, 5000]


@pytest.fixture
def arranged_latest_month_filter_counts_each_security(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: a sum over both months counts twice; the documented filter does not.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_out, df_latest, as arranged.
    """
    df_out = _read(monkeypatch)
    df_latest = df_out[df_out["MES_REFERENCIA"] == df_out["MES_REFERENCIA"].max()]
    return df_out, df_latest


def test_both_months_together_repeat_three_codes(
    arranged_latest_month_filter_counts_each_security: tuple,
) -> None:
    """Both months together repeat three codes."""
    df_out, _ = arranged_latest_month_filter_counts_each_security
    int_codes_present_in_both_months = 3
    assert df_out["CODIGO"].duplicated().sum() == int_codes_present_in_both_months


def test_the_latest_month_lists_each_code_once(
    arranged_latest_month_filter_counts_each_security: tuple,
) -> None:
    """The latest month lists each code once."""
    _, df_latest = arranged_latest_month_filter_counts_each_security

    assert not df_latest["CODIGO"].duplicated().any()


@pytest.mark.parametrize(
    ("str_name", "dt_month"),
    [
        (_NOV, date(2026, 11, 1)),
        (_DEC, date(2026, 12, 1)),
        (f"{_STEM}Março_2027.xlsx", date(2027, 3, 1)),
    ],
)
def test_month_comes_from_the_file_name(str_name: str, *, dt_month: date) -> None:
    """The Portuguese month name, accented or not, and the year give the month."""
    assert parse_reference_month(str_name) == dt_month


@pytest.mark.parametrize(
    "str_name", ["Limites.xlsx", f"{_STEM}Dez_2026.xlsx", f"{_STEM}Dezembro_26.xlsx"]
)
def test_another_name_shape_raises(str_name: str) -> None:
    """A name without month and year is refused, never guessed."""
    with pytest.raises(ContractError, match="no reference month"):
        parse_reference_month(str_name)


def test_repeated_month_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """Two workbooks of one month would double every row."""
    dict_books = {_DEC: _SHEETS[_DEC], f"Outro_{'Dezembro_2026'}.xlsx": _SHEETS[_DEC]}

    with pytest.raises(ContractError, match="repeats"):
        _read(monkeypatch, dict_books=dict_books)


@pytest.mark.parametrize("str_suffix", [".xls", ".XLSM", ".xlsb", ".ods"])
def test_a_month_in_another_format_raises(
    monkeypatch: pytest.MonkeyPatch, *, str_suffix: str
) -> None:
    """A month that is not ``.xlsx`` must not be left out in silence."""
    _serve(
        monkeypatch,
        dict_books={_NOV: _SHEETS[_NOV]},
        tuple_other=(_DEC.replace(".xlsx", str_suffix),),
    )

    with pytest.raises(ContractError, match="not .xlsx"):
        WarrantiesStocksUnitsEtfsReader().read()


@pytest.mark.parametrize("str_sheet", [_STOCKS, _ADR, _DEB])
def test_missing_sheet_raises(monkeypatch: pytest.MonkeyPatch, *, str_sheet: str) -> None:
    """A month without one of the three sheets is refused."""
    dict_sheets = {k: v for k, v in _SHEETS[_DEC].items() if k != str_sheet}

    with pytest.raises(ContractError, match="expected sheets"):
        _read(monkeypatch, dict_books={_DEC: dict_sheets})


def test_unknown_sheet_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A new sheet is a new asset class, not something to leave out silently."""
    dict_sheets = {**_SHEETS[_DEC], "Novos": []}

    with pytest.raises(ContractError, match="expected sheets"):
        _read(monkeypatch, dict_books={_DEC: dict_sheets})


@pytest.mark.parametrize("value", [None, "1.5", 1000.5])
def test_a_limit_that_is_not_a_whole_number_raises(
    monkeypatch: pytest.MonkeyPatch, *, value: object
) -> None:
    """The limit is a count of securities."""
    dict_sheets = {**_SHEETS[_DEC], _DEB: [["KLBNA2", "BRKLBNDBS004", value]]}

    with pytest.raises(ContractError, match="whole number"):
        _read(monkeypatch, dict_books={_DEC: dict_sheets})


def test_two_matching_links_raise(monkeypatch: pytest.MonkeyPatch) -> None:
    """An ambiguous link is refused."""
    _serve(monkeypatch, dict_books=_SHEETS, int_links=2)

    with pytest.raises(ContractError, match="expected one"):
        WarrantiesStocksUnitsEtfsReader().read()


def test_a_sheet_column_cannot_take_a_name_the_reader_adds() -> None:
    """An added ``Planilha`` column would be overwritten in silence."""
    df_raw = pd.DataFrame(
        {"Código": ["A"], "ISIN": ["B"], "Limite (quantidade)": ["1"], "Planilha": ["x"]},
        dtype="string",
    )

    with pytest.raises(ContractError, match="same name"):
        normalize_sheet(df_raw)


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
    _serve(monkeypatch, dict_books=_SHEETS)
    WarrantiesStocksUnitsEtfsReader(path_raw=tmp_path).read()
    return [p.name for p in tmp_path.iterdir() if p.name != "book.xlsx"]


def test_raw_files_carry_the_source_key_names_has_3_items(
    list_names_raw_files_carry_the_source_key: list,
) -> None:
    """Raw files carry the source key names has 3 items."""
    list_names = list_names_raw_files_carry_the_source_key
    int_page_zip_and_workbook_folder_names = 3
    assert len(list_names) == int_page_zip_and_workbook_folder_names


def test_raw_file_names_start_stamps_the_source_key(
    list_names_raw_files_carry_the_source_key: list,
) -> None:
    """Raw file names start stamps the source key."""
    list_names = list_names_raw_files_carry_the_source_key

    assert all(name.startswith("warranties_stocks_units_etfs_") for name in list_names)
