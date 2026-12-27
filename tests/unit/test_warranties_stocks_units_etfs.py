"""Unit tests for the collateral acceptance limits reader (offline, fake downloads).

Every row, sheet name and file name is copied from the ZIP downloaded on 2026-12-26.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path
import zipfile

import openpyxl
import pandas as pd
import pytest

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


def _serve(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_books: dict[str, dict[str, list[list[object]]]],
    int_links: int = 1,
    tuple_other: tuple[str, ...] = (),
) -> None:
    str_link = '<a href="../x/l{}.zip">Faça o download da planilha de limites do mês atual</a>'

    def _fake(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        if not str_url.endswith(".zip"):
            str_page = "".join(str_link.format(idx) for idx in range(int_links))
            path_dest.write_text(str_page, encoding="utf-8")
            return path_dest
        with zipfile.ZipFile(path_dest, "w") as cls_zip:
            for str_other in tuple_other:
                cls_zip.writestr(str_other, b"")
            for str_name, dict_sheets in dict_books.items():
                cls_wb = openpyxl.Workbook()
                cls_wb.remove(cls_wb.active)
                for str_sheet, list_rows in dict_sheets.items():
                    cls_ws = cls_wb.create_sheet(str_sheet)
                    cls_ws.append(["Código", "ISIN", "Limite (quantidade)"])
                    for list_row in list_rows:
                        cls_ws.append(list_row)
                path_book = path_dest.parent / "book.xlsx"
                cls_wb.save(path_book)
                cls_zip.write(path_book, str_name)
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def _read(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_books: dict[str, dict[str, list[list[object]]]] = _SHEETS,
) -> pd.DataFrame:
    _serve(monkeypatch, dict_books=dict_books)
    return WarrantiesStocksUnitsEtfsReader().read()


def test_both_months_and_all_sheets_with_their_labels(monkeypatch: pytest.MonkeyPatch) -> None:
    """Six rows, the older month first, each saying its sheet and month."""
    df_out = _read(monkeypatch)

    assert list(df_out.columns[:5]) == [
        "CODIGO",
        "ISIN",
        "LIMITE_QUANTIDADE",
        "PLANILHA",
        "MES_REFERENCIA",
    ]
    assert df_out["MES_REFERENCIA"].tolist() == [date(2026, 11, 1)] * 3 + [date(2026, 12, 1)] * 3
    assert df_out["PLANILHA"].tolist() == [_STOCKS, _ADR, _DEB] * 2
    assert df_out["CODIGO"].tolist()[1] == "PETR4 BZ"
    assert df_out["LIMITE_QUANTIDADE"].dtype == "int64"
    assert df_out["LIMITE_QUANTIDADE"].tolist() == [
        209000,
        21398000,
        5000,
        342500,
        23975000,
        5000,
    ]


def test_latest_month_filter_counts_each_security_once(monkeypatch: pytest.MonkeyPatch) -> None:
    """A sum over both months counts twice; the documented filter does not."""
    df_out = _read(monkeypatch)
    df_latest = df_out[df_out["MES_REFERENCIA"] == df_out["MES_REFERENCIA"].max()]

    assert df_out["CODIGO"].duplicated().sum() == 3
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


def test_raw_files_carry_the_source_key(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """Page, ZIP and workbook folder are named after the reader."""
    _serve(monkeypatch, dict_books=_SHEETS)
    WarrantiesStocksUnitsEtfsReader(path_raw=tmp_path).read()

    list_names = [p.name for p in tmp_path.iterdir() if p.name != "book.xlsx"]
    assert len(list_names) == 3
    assert all(name.startswith("warranties_stocks_units_etfs_") for name in list_names)
