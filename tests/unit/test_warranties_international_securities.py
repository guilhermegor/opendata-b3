"""Unit tests for the international securities collateral reader (offline, fake downloads).

Every row is copied from the sheet ``Títulos Internacionais`` of the file downloaded on
2026-12-26.
"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import zipfile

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


def _serve(
    monkeypatch: pytest.MonkeyPatch,
    *,
    rows: list[list[object]],
    str_page: str | None = None,
    tuple_other: tuple[str, ...] = (),
) -> None:
    str_link = '<a href="../x/t.zip">Títulos Nacionais e Títulos soberanos Internacionais</a>'

    def _fake(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        if not str_url.endswith(".zip"):
            path_dest.write_text(str_link if str_page is None else str_page, encoding="utf-8")
            return path_dest
        cls_wb = openpyxl.Workbook()
        cls_ws = cls_wb.active
        cls_ws.title = "Títulos Internacionais"
        for list_row in [_HEADER, *rows]:
            cls_ws.append(list_row)
        cls_wb.create_sheet("Títulos Públicos Federais").append(["ID"])
        path_book = path_dest.parent / "book.xlsx"
        cls_wb.save(path_book)
        with zipfile.ZipFile(path_dest, "w") as cls_zip:
            cls_zip.write(path_book, "book.xlsx")
            for str_other in tuple_other:
                cls_zip.writestr(str_other, b"")
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def _read(monkeypatch: pytest.MonkeyPatch, *, rows: list[list[object]] = _ROWS) -> pd.DataFrame:
    _serve(monkeypatch, rows=rows)
    return WarrantiesInternationalSecuritiesReader().read()


def test_columns_and_every_row_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    """All rows come back, under B3's header labels, though ``CODIGO_TITULO`` repeats."""
    df_out = _read(monkeypatch)

    assert list(df_out.columns[:7]) == [
        "IDENTIFICADOR_DO_INSTRUMENTO",
        "TIPO_TITULO_INTERNACIONAL",
        "CODIGO_TITULO",
        "ISIN",
        "CUSIP",
        "DATA_DE_VENCIMENTO",
        "PROXIMO_PAGAMENTO_DE_COUPON",
    ]
    assert len(df_out) == len(_ROWS)
    assert df_out["CODIGO_TITULO"].duplicated().sum() == 1
    assert df_out["source_key"].iloc[0] == "warranties_international_securities"


def test_identifiers_are_text_with_leading_zeros(monkeypatch: pytest.MonkeyPatch) -> None:
    """``02079K305`` keeps its zero; the instrument id is text too."""
    df_out = _read(monkeypatch)

    assert df_out["CUSIP"].tolist()[-1] == "02079K305"
    assert df_out["IDENTIFICADOR_DO_INSTRUMENTO"].tolist()[0] == "219773"


def test_dates_are_cut_to_the_day_and_may_be_past(monkeypatch: pytest.MonkeyPatch) -> None:
    """A time of day is dropped; past maturities and coupons are kept."""
    df_out = _read(monkeypatch)

    assert df_out["DATA_DE_VENCIMENTO"].tolist()[4] == date(2028, 2, 15)
    assert df_out["DATA_DE_VENCIMENTO"].tolist()[0] == date(2026, 12, 22)
    assert df_out["PROXIMO_PAGAMENTO_DE_COUPON"].tolist()[3] == date(2026, 12, 15)


def test_adrs_and_us_stocks_have_no_maturity(monkeypatch: pytest.MonkeyPatch) -> None:
    """The stock rows carry neither date."""
    df_stocks = _read(monkeypatch).iloc[-2:]

    assert df_stocks["DATA_DE_VENCIMENTO"].isna().all()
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


def test_raw_files_carry_the_source_key(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """Page, ZIP and workbook folder are named after the reader."""
    _serve(monkeypatch, rows=_ROWS)
    WarrantiesInternationalSecuritiesReader(path_raw=tmp_path).read()

    list_names = [p.name for p in tmp_path.iterdir() if p.name != "book.xlsx"]
    assert len(list_names) == 3
    assert all(name.startswith("warranties_international_securities_") for name in list_names)
