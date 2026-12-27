"""Unit tests for the BDI Arabica coffee valid lots reader (``ValidLotsSettle``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked offline against rows copied from a **live** response (session 2026-12-10),
irregularities kept: each row is one position **wider** than the nine-column header (the extra
one always ``null``), and the tier label carries a double space (``Z26  - Vértice 0.5``).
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
    BDI_DERIVATIVES_VALID_LOTS_SETTLEMENT_ARABICA_COFFEE_CONTRACTS as CONTRACT,
)
from opendata_b3.daily_bulletin import (
    BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader as Reader,
)


_DATE = date(2026, 12, 10)
# Header exactly as the API sends it, hidden TckrSymb and NonStandard included.
_COLUMNS = [
    "Tckr",
    "TckrSymb",
    "Agio",
    "Base",
    "DesAgio",
    "NonStandard",
    "Total",
    "Perce",
    "PerceDesagio",
]
# The 2026-12-10 session, as raw JSON text; each row is ten positions against nine columns.
_RAW_ROWS = (
    '[["Z26","Z26  - V\\u00E9rtice 0.0",0,165,351,0,516,96.09,0,null],'
    '["Z26","Z26  - V\\u00E9rtice 0.5",0,0,3,0,3,0.56,0.5,null],'
    '["Z26","Z26  - V\\u00E9rtice 10.0",0,0,1,0,1,0.19,10,null],'
    '["Z26","Z26  - V\\u00E9rtice 2.5",0,0,6,0,6,1.12,2.5,null],'
    '["Z26","Z26  - V\\u00E9rtice 4.0",0,3,5,0,8,1.49,4,null],'
    '["Z26","Z26  - V\\u00E9rtice 4.5",0,0,3,0,3,0.56,4.5,null]]'
)


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    str_raw_rows: str,
    list_urls: list[str] | None = None,
) -> None:
    """Serve ``str_raw_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    str_raw_rows : str
        The page-1 ``values`` array as raw JSON text, so number literals keep their digits.
    list_urls : list of str, optional
        When given, every requested URL is appended to it.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        if list_urls is not None:
            list_urls.append(str_url)
        int_page = int(str_url.rsplit("/", 2)[1])
        str_values = str_raw_rows if int_page == 1 else "[]"
        str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            f'{{"table": {{"columns": {str_columns}, "values": {str_values}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, str_raw_rows=_RAW_ROWS)


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return Reader(_DATE).read()


def test_url_targets_the_endpoint_page() -> None:
    """The URL names ``ValidLotsSettle``, carries no ``?sort=`` and reads to the empty page."""
    str_url = Reader(_DATE).build_url(1)
    assert str_url.endswith("/ValidLotsSettle/2026-12-10/2026-12-10/1/1000")


def test_reader_is_declared_unsorted() -> None:
    """The URL names ``ValidLotsSettle``, carries no ``?sort=`` and reads to the empty page."""
    assert Reader.str_sort is None


def test_reader_is_declared_paginated() -> None:
    """The URL names ``ValidLotsSettle``, carries no ``?sort=`` and reads to the empty page."""
    assert Reader.int_max_pages is None


def test_read_returns_every_fixture_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """A one-page session costs two requests: the page, then the empty page that ends it."""
    list_urls: list[str] = []
    _install_download(monkeypatch, str_raw_rows=_RAW_ROWS, list_urls=list_urls)
    df_out = Reader(_DATE).read()
    assert len(df_out) == 6


def test_read_requests_two_pages_then_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    """A one-page session costs two requests: the page, then the empty page that ends it."""
    list_urls: list[str] = []
    _install_download(monkeypatch, str_raw_rows=_RAW_ROWS, list_urls=list_urls)
    Reader(_DATE).read()
    assert [str_url.rsplit("/", 2)[1] for str_url in list_urls] == ["1", "2"]


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """The tier label is unique per row; the expiration code alone is not."""
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


def test_read_returns_a_single_expiration_code(df_out: pd.DataFrame) -> None:
    """The tier label is unique per row; the expiration code alone is not."""
    assert set(df_out["TCKR"]) == {"Z26"}


def test_read_keeps_the_tckr_symb_value_of_row_1(df_out: pd.DataFrame) -> None:
    """The tier label is unique per row; the expiration code alone is not."""
    assert df_out["TCKR_SYMB"].iloc[1] == "Z26  - Vértice 0.5"


def test_read_puts_the_contract_columns_first_in_order(df_out: pd.DataFrame) -> None:
    """The nine source columns arrive typed as declared, in the source order."""
    assert list(df_out.columns[:9]) == list(CONTRACT.tuple_required)


def test_read_types_the_lot_counts_as_int64(df_out: pd.DataFrame) -> None:
    """The nine source columns arrive typed as declared, in the source order."""
    tuple_counts = ("AGIO", "BASE", "DES_AGIO", "NON_STANDARD", "TOTAL")
    assert [df_out[str_col].dtype.name for str_col in tuple_counts] == ["Int64"] * 5


def test_read_keeps_the_base_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The nine source columns arrive typed as declared, in the source order."""
    assert df_out["BASE"].iloc[0] == 165


def test_read_keeps_the_total_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The nine source columns arrive typed as declared, in the source order."""
    assert df_out["TOTAL"].iloc[0] == 516


def test_total_is_the_sum_of_the_lot_categories(df_out: pd.DataFrame) -> None:
    """``TOTAL`` is ``AGIO + BASE + DES_AGIO + NON_STANDARD`` on every live row."""
    ser_sum = df_out["AGIO"] + df_out["BASE"] + df_out["DES_AGIO"] + df_out["NON_STANDARD"]
    assert (ser_sum == df_out["TOTAL"]).all()


def test_percentages_are_exact(df_out: pd.DataFrame) -> None:
    """Percentages equal the source's printed digits as Decimal, never a binary float."""
    assert df_out["PERCE"].tolist()[:3] == [Decimal("96.09"), Decimal("0.56"), Decimal("0.19")]


def test_discount_percentages_are_exact(df_out: pd.DataFrame) -> None:
    """Percentages equal the source's printed digits as Decimal, never a binary float."""
    assert df_out["PERCE_DESAGIO"].tolist()[:3] == [Decimal("0"), Decimal("0.5"), Decimal("10")]


def test_read_returns_perce_as_decimals(df_out: pd.DataFrame) -> None:
    """Percentages equal the source's printed digits as Decimal, never a binary float."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PERCE"])


def test_read_keeps_the_perce_text_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``96.10`` stays ``96.10`` (exponent -2); a float round-trip would print ``96.1``."""
    _install_download(
        monkeypatch, str_raw_rows='[["Z26","Z26  - V\\u00E9rtice 0.0",0,1,1,0,2,96.10,0.50,null]]'
    )
    df_out = Reader(_DATE).read()
    assert str(df_out["PERCE"].iloc[0]) == "96.10"


def test_read_keeps_the_perce_exponent_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``96.10`` stays ``96.10`` (exponent -2); a float round-trip would print ``96.1``."""
    _install_download(
        monkeypatch, str_raw_rows='[["Z26","Z26  - V\\u00E9rtice 0.0",0,1,1,0,2,96.10,0.50,null]]'
    )
    df_out = Reader(_DATE).read()
    assert df_out["PERCE"].iloc[0].as_tuple().exponent == -2


def test_read_keeps_the_perce_desagio_exponent_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """``96.10`` stays ``96.10`` (exponent -2); a float round-trip would print ``96.1``."""
    _install_download(
        monkeypatch, str_raw_rows='[["Z26","Z26  - V\\u00E9rtice 0.0",0,1,1,0,2,96.10,0.50,null]]'
    )
    df_out = Reader(_DATE).read()
    assert df_out["PERCE_DESAGIO"].iloc[0].as_tuple().exponent == -2


def test_the_unnamed_null_tail_is_not_published(df_out: pd.DataFrame) -> None:
    """The tenth position is dropped: it is always null, and no column names it."""
    assert not [str_col for str_col in df_out.columns if str_col.startswith("Unnamed")]


def test_the_contract_ends_at_the_last_named_column(df_out: pd.DataFrame) -> None:
    """The tenth position is dropped: it is always null, and no column names it."""
    assert CONTRACT.tuple_required[-1] == "PERCE_DESAGIO"


def test_an_unnamed_value_is_an_error_not_a_silent_drop(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real value in the position no column names fails loudly instead of vanishing."""
    _install_download(
        monkeypatch, str_raw_rows='[["Z26","Z26  - V\\u00E9rtice 0.0",0,1,1,0,2,100,0,7]]'
    )

    with pytest.raises(ValueError, match="unnamed tail"):
        Reader(_DATE).read()


def test_reader_declares_no_field_renames(df_out: pd.DataFrame) -> None:
    """No rename: every column traces straight back to the payload's field name."""
    assert Reader.dict_field_renames is None


def test_read_keeps_the_source_field_names(df_out: pd.DataFrame) -> None:
    """No rename: every column traces straight back to the payload's field name."""
    assert {"AGIO", "BASE", "DES_AGIO", "NON_STANDARD", "PERCE"} <= set(df_out.columns)


def test_read_publishes_no_inferred_column(df_out: pd.DataFrame) -> None:
    """No rename: every column traces straight back to the payload's field name."""
    assert not [str_col for str_col in df_out.columns if str_col.startswith("INFERIDO_")]


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(CONTRACT.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = set(Reader.dict_dtypes) | set(Reader.list_decimal_cols)
    assert set_source_cols == set_declared


def test_reader_declares_no_date_columns(df_out: pd.DataFrame) -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    assert Reader.list_date_cols is None


def test_a_session_without_data_is_a_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-06) returns no rows; the contract still holds."""
    _install_download(monkeypatch, str_raw_rows="[]")
    df_out = Reader(date(2026, 11, 20)).read()
    assert isinstance(df_out, pd.DataFrame)


def test_a_session_without_data_has_no_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-06) returns no rows; the contract still holds."""
    _install_download(monkeypatch, str_raw_rows="[]")
    df_out = Reader(date(2026, 11, 20)).read()
    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-06) returns no rows; the contract still holds."""
    _install_download(monkeypatch, str_raw_rows="[]")
    df_out = Reader(date(2026, 11, 20)).read()
    assert list(df_out.columns[:9]) == list(CONTRACT.tuple_required)


def test_the_contract_is_full_column() -> None:
    """A column B3 adds is reported as drift."""
    assert CONTRACT.bool_full_column is True


def test_the_contract_requires_every_source_column() -> None:
    """A column B3 adds is reported as drift."""
    assert len(CONTRACT.tuple_required) == len(_COLUMNS)


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the first page URL."""
    assert (
        df_out["source_key"] == "bdi_derivatives_valid_lots_settlement_arabica_coffee_contracts"
    ).all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the first page URL."""
    assert df_out["url"].iloc[0].endswith("/ValidLotsSettle/2026-12-10/2026-12-10/1/1000")


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    str_name = "BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader"
    assert getattr(daily_bulletin, str_name) is Reader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    str_name = "BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader"
    assert str_name in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    str_name = "BdiDerivativesValidLotsSettlementArabicaCoffeeContractsReader"
    assert not hasattr(opendata_b3, str_name)
