"""Unit tests for the BDI analytical framework of open positions reader (``AnalyticalFramework2``).

The fixture rows are excerpts of **live** responses (queried 2026-12-08), irregularities kept.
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
from opendata_b3._internal.config.contracts import BDI_ANALYTICAL_FRAMEWORK
from opendata_b3.daily_bulletin import BdiAnalyticalFrameworkReader


_DATE = date(2026, 12, 7)
# Header exactly as the API sends it.
_COLUMNS = ["DateRef", "TckrSymb", "Asst", "tipo", "OpnIntrst", "RefValue"]
_ROWS = [
    [
        "2026-12-07T00:00:00",
        "Opções sobre Futuro de D11 - opção sobre futuro - compra",
        "D11",
        "INTEREST RATE",
        5,
        0.07,
    ],
    [
        "2026-12-07T00:00:00",
        "Opções sobre Futuro de D17 - opção sobre futuro - venda",
        "D17",
        "INTEREST RATE",
        10000,
        142.5,
    ],
    ["2026-12-07T00:00:00", "Dólar da Nova Zelândia - futuro", "NZD", "FX RATE", 1, 229.93717],
]


def _install_download(monkeypatch: pytest.MonkeyPatch, *, list_rows: list[list[object]]) -> None:
    """Serve ``list_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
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
        int_page = int(str_url.rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": list_rows if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt rows as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, list_rows=_ROWS)


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiAnalyticalFrameworkReader(_DATE).read()


def test_url_targets_the_endpoint_page() -> None:
    """A single, unsorted page, so the URL has no ``?sort=``."""
    str_url = BdiAnalyticalFrameworkReader(_DATE).build_url(1)
    assert str_url.endswith("/AnalyticalFramework2/2026-12-07/2026-12-07/1/1000")


def test_reader_is_declared_single_page() -> None:
    """A single, unsorted page, so the URL has no ``?sort=``."""
    assert BdiAnalyticalFrameworkReader.int_max_pages == 1


def test_reader_is_declared_unsorted() -> None:
    """A single, unsorted page, so the URL has no ``?sort=``."""
    assert BdiAnalyticalFrameworkReader.str_sort is None


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """The source columns arrive typed as declared, in the source order."""
    assert len(df_out) == 3


def test_read_puts_the_contract_columns_first_in_order(df_out: pd.DataFrame) -> None:
    """The source columns arrive typed as declared, in the source order."""
    int_n = len(BDI_ANALYTICAL_FRAMEWORK.tuple_required)
    assert list(df_out.columns[:int_n]) == list(BDI_ANALYTICAL_FRAMEWORK.tuple_required)


@pytest.mark.parametrize("str_col", BdiAnalyticalFrameworkReader.list_decimal_cols)
def test_read_returns_decimal_columns_as_decimals(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The source columns arrive typed as declared, in the source order."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


def test_read_keeps_the_date_ref_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, never a binary float."""
    assert df_out["DATE_REF"].iloc[0] == _DATE


def test_read_keeps_the_tckr_symb_text_of_row_0(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, never a binary float."""
    assert (
        str(df_out["TCKR_SYMB"].iloc[0])
        == "Opções sobre Futuro de D11 - opção sobre futuro - compra"
    )


def test_read_keeps_the_ref_value_text_of_row_0(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, never a binary float."""
    assert str(df_out["REF_VALUE"].iloc[0]) == "0.07"


def test_read_keeps_the_ref_value_value_of_row_2(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, never a binary float."""
    assert df_out["REF_VALUE"].iloc[2] == Decimal("229.93717")


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_ANALYTICAL_FRAMEWORK.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiAnalyticalFrameworkReader.dict_dtypes)
        | set(BdiAnalyticalFrameworkReader.list_date_cols or ())
        | set(BdiAnalyticalFrameworkReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_a_session_without_data_has_no_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiAnalyticalFrameworkReader(date(2026, 11, 20)).read()
    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiAnalyticalFrameworkReader(date(2026, 11, 20)).read()
    assert list(df_out.columns[: len(BDI_ANALYTICAL_FRAMEWORK.tuple_required)]) == list(
        BDI_ANALYTICAL_FRAMEWORK.tuple_required
    )


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the page URL."""
    assert (df_out["source_key"] == "bdi_analytical_framework").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the page URL."""
    assert df_out["url"].iloc[0].endswith("/AnalyticalFramework2/2026-12-07/2026-12-07/1/1000")


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiAnalyticalFrameworkReader is BdiAnalyticalFrameworkReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert "BdiAnalyticalFrameworkReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert not hasattr(opendata_b3, "BdiAnalyticalFrameworkReader")
