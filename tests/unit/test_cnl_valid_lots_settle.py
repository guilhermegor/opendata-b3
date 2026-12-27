"""Unit tests for the BDI Conilon valid lots reader.

The fixture rows are copied from **live** ``CNLValidLotsSettle`` responses (queried 2026-12-10),
irregularities kept: each row is one position **wider** than the eight-column header (the extra
one always ``null``), the tier label carries a double space (``F27  - Vértice 0.0``), and three
field names disagree with their own labels.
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
from opendata_b3._internal.config.contracts import BDI_CNL_VALID_LOTS_SETTLE
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.daily_bulletin import BdiCnlValidLotsSettleReader


_DATE = date(2026, 12, 9)
# Header exactly as the API sends it, hidden TckrSymb included.
_COLUMNS = ["Tckr", "TckrSymb", "Agio", "Base", "DesAgio", "Total", "Perce", "PerceDesagio"]
# The 2026-12-09 session; the row is nine positions wide against eight columns.
_ROWS = [["F27", "F27  - Vértice 0.0", 0, 0, 20, 20, 100, 0, None]]


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    list_rows: list[list[object]],
    list_urls: list[str] | None = None,
) -> None:
    """Serve ``list_rows`` as page 1 of the endpoint and an empty page after it.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    list_rows : list of list of object
        Positional rows of the single page.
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
    """Serve the real row as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, list_rows=_ROWS)


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiCnlValidLotsSettleReader(_DATE).read()


def test_url_targets_the_endpoint_page() -> None:
    """The URL names ``CNLValidLotsSettle`` and carries no ``?sort=``."""
    str_url = BdiCnlValidLotsSettleReader(_DATE).build_url(1)
    assert str_url.endswith("/CNLValidLotsSettle/2026-12-09/2026-12-09/1/1000")


def test_reader_is_declared_unsorted() -> None:
    """The URL names ``CNLValidLotsSettle`` and carries no ``?sort=``."""
    assert BdiCnlValidLotsSettleReader.str_sort is None


def test_reader_is_declared_paginated() -> None:
    """The URL names ``CNLValidLotsSettle`` and carries no ``?sort=``."""
    assert BdiCnlValidLotsSettleReader.int_max_pages is None


def test_read_returns_every_fixture_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """A one-row session costs two requests: the page, then the empty page that ends it."""
    list_urls: list[str] = []
    _install_download(monkeypatch, list_rows=_ROWS, list_urls=list_urls)
    df_out = BdiCnlValidLotsSettleReader(_DATE).read()
    assert len(df_out) == 1


def test_read_requests_two_pages_then_stops(monkeypatch: pytest.MonkeyPatch) -> None:
    """A one-row session costs two requests: the page, then the empty page that ends it."""
    list_urls: list[str] = []
    _install_download(monkeypatch, list_rows=_ROWS, list_urls=list_urls)
    BdiCnlValidLotsSettleReader(_DATE).read()
    assert [str_url.rsplit("/", 2)[1] for str_url in list_urls] == ["1", "2"]


def test_read_puts_the_source_columns_first_in_order(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert list(df_out.columns[:8]) == list(BDI_CNL_VALID_LOTS_SETTLE.tuple_required)


def test_read_keeps_the_tckr_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert df_out["TCKR"].iloc[0] == "F27"


def test_read_keeps_the_tckr_symb_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert df_out["TCKR_SYMB"].iloc[0] == "F27  - Vértice 0.0"


def test_read_types_the_lot_counts_as_int64(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert [df_out[str_col].dtype.name for str_col in ("AGIO", "BASE", "DES_AGIO", "TOTAL")] == [
        "Int64"
    ] * 4


def test_read_keeps_the_des_agio_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert df_out["DES_AGIO"].iloc[0] == 20


def test_read_keeps_the_perce_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert df_out["PERCE"].iloc[0] == Decimal("100")


def test_read_keeps_the_perce_desagio_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert df_out["PERCE_DESAGIO"].iloc[0] == Decimal("0")


def test_read_returns_perce_as_decimals(df_out: pd.DataFrame) -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PERCE"])


def test_fractional_percentages_stay_exact(monkeypatch: pytest.MonkeyPatch) -> None:
    """A fractional percentage equals its source text, never a binary float.

    The Conilon table has only served whole numbers so far, so the counts and percentages are
    borrowed from two real rows of the Arabica sibling (``ValidLotsSettle``, 2026-12-09). That
    table has a different, nine-column layout; its ``NonStandard`` value (``0`` on both rows) is
    dropped here to fit this header. The rows test decimal parsing, not the Arabica layout.
    """
    _install_download(
        monkeypatch,
        list_rows=[
            ["Z26", "Z26  - Vértice 0.5", 0, 0, 3, 3, 0.56, 0.5, None],
            ["Z26", "Z26  - Vértice 4.0", 0, 3, 5, 8, 1.49, 4, None],
        ],
    )
    df_out = BdiCnlValidLotsSettleReader(_DATE).read()
    assert df_out["PERCE"].tolist() == [Decimal("0.56"), Decimal("1.49")]


def test_fractional_discount_percentages_stay_exact(monkeypatch: pytest.MonkeyPatch) -> None:
    """A fractional percentage equals its source text, never a binary float.

    The Conilon table has only served whole numbers so far, so the counts and percentages are
    borrowed from two real rows of the Arabica sibling (``ValidLotsSettle``, 2026-12-09). That
    table has a different, nine-column layout; its ``NonStandard`` value (``0`` on both rows) is
    dropped here to fit this header. The rows test decimal parsing, not the Arabica layout.
    """
    _install_download(
        monkeypatch,
        list_rows=[
            ["Z26", "Z26  - Vértice 0.5", 0, 0, 3, 3, 0.56, 0.5, None],
            ["Z26", "Z26  - Vértice 4.0", 0, 3, 5, 8, 1.49, 4, None],
        ],
    )
    df_out = BdiCnlValidLotsSettleReader(_DATE).read()
    assert df_out["PERCE_DESAGIO"].tolist() == [Decimal("0.5"), Decimal("4")]


def test_the_unnamed_null_tail_is_trimmed_not_published(df_out: pd.DataFrame) -> None:
    """The ninth position is dropped: it is always null, and no column names it."""
    assert list(df_out.columns) == list(BDI_CNL_VALID_LOTS_SETTLE.tuple_required) + list(
        BDI_CNL_VALID_LOTS_SETTLE.PROVENANCE_COLUMNS
    )


def test_an_unnamed_value_is_an_error_not_a_silent_drop(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real value in the position no column names fails loudly instead of vanishing."""
    _install_download(
        monkeypatch, list_rows=[["F27", "F27  - Vértice 0.0", 0, 0, 20, 20, 100, 0, 7]]
    )

    with pytest.raises(ValueError, match="unnamed tail"):
        BdiCnlValidLotsSettleReader(_DATE).read()


def test_reader_declares_no_field_renames(df_out: pd.DataFrame) -> None:
    """``Base`` is not renamed to its label ``Ágio+``: columns follow the source's identifiers."""
    assert BdiCnlValidLotsSettleReader.dict_field_renames is None


def test_read_keeps_the_source_field_names(df_out: pd.DataFrame) -> None:
    """``Base`` is not renamed to its label ``Ágio+``: columns follow the source's identifiers."""
    assert {"AGIO", "BASE", "DES_AGIO", "PERCE"} <= set(df_out.columns)


def test_read_does_not_publish_a_renamed_premium_column(df_out: pd.DataFrame) -> None:
    """``Base`` is not renamed to its label ``Ágio+``: columns follow the source's identifiers."""
    assert "AGIO_PLUS" not in df_out.columns


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_CNL_VALID_LOTS_SETTLE.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = set(BdiCnlValidLotsSettleReader.dict_dtypes) | set(
        BdiCnlValidLotsSettleReader.list_decimal_cols
    )
    assert set_source_cols == set_declared


def test_a_session_without_data_is_a_frame(monkeypatch: pytest.MonkeyPatch) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-05) returns no rows; the contract still holds."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiCnlValidLotsSettleReader(date(2026, 11, 20)).read()
    assert isinstance(df_out, pd.DataFrame)


def test_a_session_without_data_has_no_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-05) returns no rows; the contract still holds."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiCnlValidLotsSettleReader(date(2026, 11, 20)).read()
    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-05) returns no rows; the contract still holds."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiCnlValidLotsSettleReader(date(2026, 11, 20)).read()
    assert list(df_out.columns[:8]) == list(BDI_CNL_VALID_LOTS_SETTLE.tuple_required)


def test_the_contract_is_full_column() -> None:
    """The contract pins the whole header, so the drift job flags a column B3 adds."""
    assert BDI_CNL_VALID_LOTS_SETTLE.bool_full_column is True


def test_the_contract_requires_every_source_column() -> None:
    """The contract pins the whole header, so the drift job flags a column B3 adds."""
    assert len(BDI_CNL_VALID_LOTS_SETTLE.tuple_required) == len(_COLUMNS)


def test_a_missing_column_is_a_contract_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A header without ``PerceDesagio`` fails the read instead of yielding a short frame."""
    monkeypatch.setattr(f"{__name__}._COLUMNS", _COLUMNS[:-1])
    _install_download(monkeypatch, list_rows=[["F27", "F27  - Vértice 0.0", 0, 0, 20, 20, 100]])

    with pytest.raises(ContractError, match="PERCE_DESAGIO"):
        BdiCnlValidLotsSettleReader(_DATE).read()


def test_read_puts_the_contract_columns_first_in_order(monkeypatch: pytest.MonkeyPatch) -> None:
    """A column B3 adds is kept at read time; flagging it is the drift job's work."""
    monkeypatch.setattr(f"{__name__}._COLUMNS", [*_COLUMNS, "NonStandard"])
    _install_download(
        monkeypatch, list_rows=[["F27", "F27  - Vértice 0.0", 0, 0, 20, 20, 100, 0, 5]]
    )
    df_out = BdiCnlValidLotsSettleReader(_DATE).read()
    assert list(df_out.columns[:9]) == [*BDI_CNL_VALID_LOTS_SETTLE.tuple_required, "NON_STANDARD"]


def test_read_keeps_the_non_standard_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A column B3 adds is kept at read time; flagging it is the drift job's work."""
    monkeypatch.setattr(f"{__name__}._COLUMNS", [*_COLUMNS, "NonStandard"])
    _install_download(
        monkeypatch, list_rows=[["F27", "F27  - Vértice 0.0", 0, 0, 20, 20, 100, 0, 5]]
    )
    df_out = BdiCnlValidLotsSettleReader(_DATE).read()
    assert df_out["NON_STANDARD"].iloc[0] == 5  # undeclared: passes through as sent


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the first page URL."""
    assert (df_out["source_key"] == "bdi_cnl_valid_lots_settle").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the first page URL."""
    assert df_out["url"].iloc[0].endswith("/CNLValidLotsSettle/2026-12-09/2026-12-09/1/1000")


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiCnlValidLotsSettleReader is BdiCnlValidLotsSettleReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert "BdiCnlValidLotsSettleReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert not hasattr(opendata_b3, "BdiCnlValidLotsSettleReader")
