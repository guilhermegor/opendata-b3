"""Unit tests for the sovereign bonds collateral reader (offline: every download is a fake).

The page and workbook shapes are copied from the live source (2026-12-10): a static page whose link
*Títulos Nacionais e Títulos soberanos Internacionais para depósito em garantia* points, by a
``../`` path, at a ZIP holding one workbook; its sheet ``Títulos Públicos Federais`` mixes real
Excel dates with ``dd/mm/yyyy`` text, tab-prefixed ``ID`` cells and space-padded ``Sub Tipo``
cells.
"""

from __future__ import annotations

import datetime
import io
from pathlib import Path

from _downloads import recording, run_all, serve_downloads, zip_bytes
import openpyxl
import pandas as pd
import pytest

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.warranties import (
    WarrantiesBrSovereignBondsReader,
    WarrantiesInternationalSecuritiesReader,
)
from opendata_b3.warranties.warranties_br_sovereign_bonds import (
    WARRANTIES_PAGE_URL,
    find_workbook_zip_url,
    normalize_sheet,
)


_ZIP_HREF = "../../../../../../../data/files/85/F3/C%C3%B3digos%20de%20T%C3%ADtulos.zip"
_ZIP_URL = "https://www.b3.com.br/data/files/85/F3/C%C3%B3digos%20de%20T%C3%ADtulos.zip"
_HEADER = ["ID", "Ativo", "ISIN", "Sub Tipo", "Identificador da Garantia", "Vencimento"]
_ROWS = [
    [
        400000078219,
        "Tesouro Prefixado 2027",
        "BRSTNCLTN8C3",
        "LTN",
        100000,
        datetime.datetime(2027, 1, 1),
    ],
    [
        "\t\n200002155430",
        "Tesouro IPCA+ 2027 ",
        "BRSTNCNTB7V7",
        "NTN-B     ",
        "760197",
        "15/05/2027",
    ],
    [
        10010325,
        "Tesouro IPCA+ 2028",
        "BRSTNCNTB4F7",
        "NTN-B",
        760197,
        datetime.datetime(2028, 2, 15),
    ],
    [10010325, "Tesouro IPCA+2028", "BRSTNCNTB4F7", "NTN-B     ", "760197", "15/02/2028"],
]


def _page(
    str_href: str = _ZIP_HREF, *, str_text: str = "Títulos Nacionais e Títulos soberanos"
) -> str:
    return (
        '<p><a href="other.docx">Modelo de Carta</a></p>'
        f'<p class="primary-text"><span> </span><a href="{str_href}">{str_text}</a></p>'
    )


def _workbook_bytes(*, str_sheet: str = "Títulos Públicos Federais") -> bytes:
    """Build the sovereign bonds workbook.

    Parameters
    ----------
    str_sheet : str
        Name of the data sheet.

    Returns
    -------
    bytes
        The XLSX file.
    """
    cls_wb = openpyxl.Workbook()
    cls_ws = cls_wb.active
    cls_ws.title = str_sheet
    run_all(map(cls_ws.append, [_HEADER, *_ROWS]))
    cls_wb.create_sheet("Títulos Internacionais").append(["Identificador do Instrumento"])
    cls_buffer = io.BytesIO()
    cls_wb.save(cls_buffer)
    return cls_buffer.getvalue()


def _fake_downloads(
    monkeypatch: pytest.MonkeyPatch,
    *,
    str_sheet: str = "Títulos Públicos Federais",
    n_xlsx: int = 1,
) -> list[str]:
    list_urls: list[str] = []
    bytes_book = _workbook_bytes(str_sheet=str_sheet)
    bytes_zip = zip_bytes({f"book{idx}.xlsx": bytes_book for idx in range(n_xlsx)})
    serve_downloads(
        monkeypatch,
        fn_answer=recording(
            list_urls,
            fn_answer=lambda str_url: (
                _page().encode("utf-8") if str_url == WARRANTIES_PAGE_URL else bytes_zip
            ),
        ),
    )
    return list_urls


def _sheet(**kwargs: list[object]) -> pd.DataFrame:
    dict_cols: dict[str, list[object]] = {
        "ID": ["1"],
        "Ativo": ["Tesouro Selic 2027"],
        "ISIN": ["BRSTNCLF1RG5"],
        "Sub Tipo": ["LFT"],
        "Identificador da Garantia": ["210100"],
        "Vencimento": ["2027-03-01 00:00:00"],
    }
    dict_cols.update(kwargs)
    return pd.DataFrame(dict_cols, dtype="string")


def test_zip_link_is_resolved_against_the_page_url() -> None:
    """The link is found by its text and its ``../`` path becomes the absolute ``/data`` URL."""
    assert find_workbook_zip_url(_page(), str_page_url=WARRANTIES_PAGE_URL) == _ZIP_URL


def test_zip_link_matches_text_split_across_tags() -> None:
    """Markup inside the anchor does not hide its text."""
    str_html = _page(str_text="<strong>Títulos</strong> Nacionais e Internacionais")
    assert find_workbook_zip_url(str_html, str_page_url=WARRANTIES_PAGE_URL) == _ZIP_URL


def test_zip_link_missing_raises() -> None:
    """A page without the link fails loudly instead of fetching something else."""
    with pytest.raises(ContractError, match="expected one"):
        find_workbook_zip_url(
            _page(str_text="Emissores aceitos"), str_page_url=WARRANTIES_PAGE_URL
        )


def test_zip_link_ambiguous_raises() -> None:
    """Two different matching targets are refused, never guessed between."""
    str_html = _page() + _page(str_href="../x/Outro.zip")
    with pytest.raises(ContractError, match="expected one"):
        find_workbook_zip_url(str_html, str_page_url=WARRANTIES_PAGE_URL)


@pytest.fixture
def df_out_normalize_cleans_whitespace_and_parses_both() -> pd.DataFrame:
    """Arrange the case below.

    Tab-prefixed IDs, padded subtypes and Excel-or-text dates all come out clean.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    df_raw = _sheet(
        ID=["\t\n200002155430", "10"],
        Ativo=["A", "B "],
        ISIN=["X", "Y"],
        **{
            "Sub Tipo": ["NTN-B     ", "LTN"],
            "Identificador da Garantia": ["760197", "100000"],
            "Vencimento": ["15/05/2027", "2028-02-15 00:00:00"],
        },
    )
    return normalize_sheet(df_raw)


def test_normalize_cleans_whitespace_and_parses_both_date_with_the_columns_in_order(
    df_out_normalize_cleans_whitespace_and_parses_both: pd.DataFrame,
) -> None:
    """Normalize cleans whitespace and parses both date with the columns in order."""
    df_out = df_out_normalize_cleans_whitespace_and_parses_both

    assert list(df_out.columns) == [
        "ID",
        "ATIVO",
        "ISIN",
        "SUB_TIPO",
        "IDENTIFICADOR_DA_GARANTIA",
        "VENCIMENTO",
    ]


def test_normalize_cleans_whitespace_and_parses_both_date_forms_with_the_id_values(
    df_out_normalize_cleans_whitespace_and_parses_both: pd.DataFrame,
) -> None:
    """Normalize cleans whitespace and parses both date forms with the id values."""
    df_out = df_out_normalize_cleans_whitespace_and_parses_both

    assert df_out["ID"].tolist() == ["200002155430", "10"]


def test_normalize_cleans_whitespace_and_parses_both_date_with_the_sub_tipo_values(
    df_out_normalize_cleans_whitespace_and_parses_both: pd.DataFrame,
) -> None:
    """Normalize cleans whitespace and parses both date with the sub tipo values."""
    df_out = df_out_normalize_cleans_whitespace_and_parses_both

    assert df_out["SUB_TIPO"].tolist() == ["NTN-B", "LTN"]


def test_normalize_cleans_whitespace_and_parses_both_date_with_the_ativo_values(
    df_out_normalize_cleans_whitespace_and_parses_both: pd.DataFrame,
) -> None:
    """Normalize cleans whitespace and parses both date with the ativo values."""
    df_out = df_out_normalize_cleans_whitespace_and_parses_both

    assert df_out["ATIVO"].tolist() == ["A", "B"]


def test_normalize_cleans_whitespace_and_parses_both_date_with_the_vencimento_values(
    df_out_normalize_cleans_whitespace_and_parses_both: pd.DataFrame,
) -> None:
    """Normalize cleans whitespace and parses both date with the vencimento values."""
    df_out = df_out_normalize_cleans_whitespace_and_parses_both

    assert df_out["VENCIMENTO"].tolist() == [
        datetime.date(2027, 5, 15),
        datetime.date(2028, 2, 15),
    ]


def test_normalize_keeps_repeated_entries() -> None:
    """Rows repeating an ``ID`` or an ``ISIN`` are B3's own entries and are never dropped."""
    df_out = normalize_sheet(
        _sheet(
            ID=["1", "1"],
            Ativo=["a", "b"],
            ISIN=["X", "X"],
            **{
                "Sub Tipo": ["LTN", "LTN"],
                "Identificador da Garantia": ["1", "1"],
                "Vencimento": ["2027-01-01 00:00:00"] * 2,
            },
        )
    )
    assert len(df_out) == 2


@pytest.fixture
def df_out() -> pd.DataFrame:
    """Arrange this case: an added column does not break the read and is not dropped.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return normalize_sheet(_sheet().assign(**{"Preço Unitário": [" 1,5 "]}).astype("string"))


def test_normalize_keeps_a_column_b3_adds_as_text_with_the_preco_unitario_values(
    df_out: pd.DataFrame,
) -> None:
    """Normalize keeps a column b3 adds as text with the preco unitario values."""
    assert df_out["PRECO_UNITARIO"].tolist() == ["1,5"]


def test_normalize_keeps_a_column_b3_adds_as_text_typing_preco_unitario(
    df_out: pd.DataFrame,
) -> None:
    """Normalize keeps a column b3 adds as text typing preco unitario."""
    assert df_out["PRECO_UNITARIO"].dtype == "string"


def test_normalize_ignores_an_empty_unnamed_column() -> None:
    """A formatted-but-empty trailing column is not data."""
    df_raw = _sheet().assign(**{"Unnamed: 6": pd.array([pd.NA], dtype="string")})
    assert len(normalize_sheet(df_raw)) == 1


def test_normalize_rejects_a_blank_expiry() -> None:
    """A bond without a maturity is a broken row, not a date to invent."""
    with pytest.raises(ContractError, match="blank"):
        normalize_sheet(_sheet(Vencimento=[pd.NA]))


def test_normalize_rejects_an_unparseable_expiry() -> None:
    """Free text in ``Vencimento`` is rejected with the offending value."""
    with pytest.raises(ContractError, match="'amanhã'"):
        normalize_sheet(_sheet(Vencimento=["amanhã"]))


def test_normalize_rejects_an_impossible_day_first_date() -> None:
    """``31/02/2027`` has the right shape and is still not a date."""
    with pytest.raises(ContractError, match="31/02/2027"):
        normalize_sheet(_sheet(Vencimento=["31/02/2027"]))


@pytest.fixture
def arranged_read_downloads_page_then_zip_and(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> tuple:
    """Arrange the case below.

    ``read`` follows the page link, reads the sheet and keeps the raw files on request.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        list_urls, df_out, as arranged.
    """
    list_urls = _fake_downloads(monkeypatch)
    df_out = WarrantiesBrSovereignBondsReader(path_raw=tmp_path).read()
    return list_urls, df_out


def test_read_downloads_page_then_zip_and_stamps_provenance_checking_urls(
    arranged_read_downloads_page_then_zip_and: tuple,
) -> None:
    """Read downloads page then zip and stamps provenance checking urls."""
    list_urls, _ = arranged_read_downloads_page_then_zip_and

    assert list_urls == [WARRANTIES_PAGE_URL, _ZIP_URL]


def test_read_downloads_page_then_zip_and_stamps_provenance_counting_out(
    arranged_read_downloads_page_then_zip_and: tuple,
) -> None:
    """Read downloads page then zip and stamps provenance counting out."""
    _, df_out = arranged_read_downloads_page_then_zip_and

    assert len(df_out) == len(_ROWS)


def test_read_downloads_page_then_zip_and_stamps_provenance_with_the_id_values(
    arranged_read_downloads_page_then_zip_and: tuple,
) -> None:
    """Read downloads page then zip and stamps provenance with the id values."""
    _, df_out = arranged_read_downloads_page_then_zip_and

    assert df_out["ID"].tolist()[1] == "200002155430"


def test_read_downloads_page_then_zip_and_stamps_with_the_vencimento_values(
    arranged_read_downloads_page_then_zip_and: tuple,
) -> None:
    """Read downloads page then zip and stamps with the vencimento values."""
    _, df_out = arranged_read_downloads_page_then_zip_and

    assert df_out["VENCIMENTO"].tolist()[1] == datetime.date(2027, 5, 15)


def test_read_downloads_page_then_zip_and_stamps_provenance_with_the_url(
    arranged_read_downloads_page_then_zip_and: tuple,
) -> None:
    """Read downloads page then zip and stamps provenance with the url."""
    _, df_out = arranged_read_downloads_page_then_zip_and

    assert (df_out["url"] == _ZIP_URL).all()


def test_read_downloads_page_then_zip_and_stamps_provenance_with_the_source_key(
    arranged_read_downloads_page_then_zip_and: tuple,
) -> None:
    """Read downloads page then zip and stamps provenance with the source key."""
    _, df_out = arranged_read_downloads_page_then_zip_and

    assert df_out["source_key"].iloc[0] == "warranties_br_sovereign_bonds"


@pytest.mark.usefixtures("arranged_read_downloads_page_then_zip_and")
def test_read_downloads_page_then_zip_and_with_tmp_path_warranties_br_sovereign(
    tmp_path: Path,
) -> None:
    """Read downloads page then zip and with tmp path warranties br sovereign."""
    assert (tmp_path / "warranties_br_sovereign_bonds_page.html").exists()


def test_read_wrong_sheet_name_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A workbook without the sovereign bonds sheet is refused, not read from another sheet."""
    _fake_downloads(monkeypatch, str_sheet="Planilha1")
    with pytest.raises(ContractError, match="none with a known name"):
        WarrantiesBrSovereignBondsReader().read()


def test_read_zip_with_two_workbooks_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """More than one workbook in the ZIP is ambiguous."""
    _fake_downloads(monkeypatch, n_xlsx=2)
    with pytest.raises(ContractError, match="expected one .xlsx"):
        WarrantiesBrSovereignBondsReader().read()


@pytest.mark.parametrize("str_col", ["ID", "ISIN"])
def test_normalize_rejects_a_blank_identifier(str_col: str) -> None:
    """A whitespace-only identifier is blank, not an empty string to pass along."""
    df_sheet = _sheet()
    df_sheet[str_col] = " \t"

    with pytest.raises(ContractError, match=f"{str_col} is blank"):
        normalize_sheet(df_sheet)


def test_normalize_rejects_a_sheet_without_rows() -> None:
    """An empty sheet is not the news that B3 accepts no bond."""
    with pytest.raises(ContractError, match="no row"):
        normalize_sheet(_sheet().iloc[0:0])


@pytest.mark.parametrize("list_added", [["ATIVO"], ["Sub_Tipo"], ["Preço", "Preco"]])
def test_normalize_rejects_an_added_header_that_becomes_a_taken_name(
    list_added: list[str],
) -> None:
    """Two columns with one name would be unreadable; the read fails instead."""
    df_raw = _sheet().assign(**dict.fromkeys(list_added, "x")).astype("string")

    with pytest.raises(ContractError, match="same name"):
        normalize_sheet(df_raw)


def test_two_readers_sharing_a_zip_name_keep_both_downloads(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """B3 names the ZIP of two readers alike; page, ZIP and workbooks stay apart."""
    _fake_downloads(monkeypatch)
    WarrantiesBrSovereignBondsReader(path_raw=tmp_path).read()
    WarrantiesInternationalSecuritiesReader()._download_workbooks(
        WARRANTIES_PAGE_URL,
        fn_find=lambda _: _ZIP_URL,
        path_dir=tmp_path,
        str_source_key="warranties_international_securities",
    )

    assert sorted(p.name for p in tmp_path.iterdir() if p.name != "book.xlsx") == [
        f"{str_key}_{str_name}"
        for str_key in ("warranties_br_sovereign_bonds", "warranties_international_securities")
        for str_name in ("C\u00f3digos de T\u00edtulos.zip", "page.html", "workbook")
    ]
