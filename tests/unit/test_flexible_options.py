"""Unit tests for the BDI flexible options reader.

The fixture rows are copied from **live** ``FlexibleOptions`` responses (queried 2026-12-10),
irregularities kept: each row is one position **wider** than the eight-column header (the extra
one always ``null``), the expiration is an ISO timestamp at midnight, ``TckrSymb`` mixes listed
tickers (``A1MD4``) with B3 series codes (``FBC``, ``OFC``), and the average prices carry up to
seven decimal places.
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
from opendata_b3._internal.config.contracts import BDI_FLEXIBLE_OPTIONS
from opendata_b3.daily_bulletin import BdiFlexibleOptionsReader


_DATE = date(2026, 12, 9)
# Header exactly as the API sends it.
_COLUMNS = [
    "TckrSymb",
    "OptionType",
    "OptionNeg",
    "DueDate",
    "NmbrBusinesses",
    "NationalVol",
    "AvrgPremium",
    "AvrgPrice",
]
_CALL_EQUITY = "Opção Flexível de Compra de Ações e Units"
# Rows of the 2026-12-09 session (and, for the index option, 2026-11-27); each row is nine
# positions wide against eight columns.
_ROWS = [
    ["A1MD4", "Compra", _CALL_EQUITY, "2027-01-11T00:00:00", 4, 466072, 15.5, 331.7, None],
    ["A1MD4", "Compra", _CALL_EQUITY, "2027-02-11T00:00:00", 1, 98042, 9.3, 355.26, None],
    [
        "FBC",
        "Compra",
        "Opção Flexível de Compra de BOVA11",
        "2027-05-11T00:00:00",
        5,
        275882,
        16.58,
        165.88,
        None,
    ],
    [
        "OFC",
        "Compra",
        "Opção Flexível de Compra de Dólar",
        "2026-12-11T00:00:00",
        1,
        3232656,
        0.5909,
        5.1,
        None,
    ],
    [
        "MUTC4",
        "Compra",
        _CALL_EQUITY,
        "2027-02-11T00:00:00",
        10,
        3809004,
        44.3644,
        791.4593137,
        None,
    ],
    [
        "FCI",
        "Compra",
        "Opção Flexível de Compra de IBOVESPA",
        "2027-01-06T00:00:00",
        16,
        26873448,
        27932.7092,
        150092.1052632,
        None,
    ],
]


def _requested_page(str_url: str) -> int:
    """Return the 1-indexed page number an endpoint URL asks for.

    Parameters
    ----------
    str_url : str
        The URL the reader requested.

    Returns
    -------
    int
        The page segment of the URL path.
    """
    return int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    dict_pages: dict[int, list[list[object]]],
    list_urls: list[str] | None = None,
) -> None:
    """Serve ``dict_pages`` by page number and an empty page after the last one.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    dict_pages : dict of {int: list of list of object}
        Positional rows of each page; a page not listed is empty.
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
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": dict_pages.get(_requested_page(str_url), []),
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the real rows as one page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _install_download(monkeypatch, dict_pages={1: _ROWS})


def test_reader_targets_the_endpoint_sorted_on_every_column() -> None:
    """The URL names ``FlexibleOptions`` and sorts on all eight fields."""
    str_url = BdiFlexibleOptionsReader(_DATE).build_url(1)

    assert "/FlexibleOptions/2026-12-09/2026-12-09/1/1000" in str_url
    assert str_url.endswith("?sort=" + BdiFlexibleOptionsReader.str_sort)
    assert BdiFlexibleOptionsReader.str_sort.split(",") == _COLUMNS
    assert BdiFlexibleOptionsReader.int_max_pages is None


def test_read_paginates_until_the_first_empty_page(monkeypatch: pytest.MonkeyPatch) -> None:
    """A session over the page cap costs three requests: two pages, then the empty one."""
    list_urls: list[str] = []
    _install_download(monkeypatch, dict_pages={1: _ROWS[:4], 2: _ROWS[4:]}, list_urls=list_urls)

    df_out = BdiFlexibleOptionsReader(_DATE).read()

    assert len(df_out) == len(_ROWS)
    assert [_requested_page(str_url) for str_url in list_urls] == [1, 2, 3]
    assert list(df_out["TCKR_SYMB"]) == [list_row[0] for list_row in _ROWS]


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The eight source columns arrive typed as declared, in the source order."""
    df_out = BdiFlexibleOptionsReader(_DATE).read()

    assert list(df_out.columns[:8]) == list(BDI_FLEXIBLE_OPTIONS.tuple_required)
    assert df_out["TCKR_SYMB"].iloc[2] == "FBC"
    assert df_out["OPTION_TYPE"].iloc[0] == "Compra"
    assert df_out["OPTION_NEG"].iloc[3] == "Opção Flexível de Compra de Dólar"
    assert df_out["DUE_DATE"].iloc[0] == date(2027, 1, 11)
    assert df_out["NMBR_BUSINESSES"].dtype.name == "Int64"
    assert df_out["NATIONAL_VOL"].iloc[0] == Decimal("466072")
    assert df_out["AVRG_PREMIUM"].iloc[3] == Decimal("0.5909")
    assert df_out["AVRG_PRICE"].iloc[4] == Decimal("791.4593137")
    for str_col in ("NATIONAL_VOL", "AVRG_PREMIUM", "AVRG_PRICE"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])


@pytest.mark.usefixtures("_patch_download")
def test_fractional_prices_stay_exact() -> None:
    """A price equals its source text, never a binary float (``9.3`` is not ``9.3000000…``)."""
    df_out = BdiFlexibleOptionsReader(_DATE).read()

    assert df_out["AVRG_PREMIUM"].iloc[1] == Decimal("9.3")
    assert df_out["AVRG_PRICE"].iloc[5] == Decimal("150092.1052632")
    assert df_out["AVRG_PREMIUM"].iloc[5] == Decimal("27932.7092")


@pytest.mark.usefixtures("_patch_download")
def test_the_unnamed_null_tail_is_trimmed_not_published() -> None:
    """The ninth position is dropped: it is always null, and no column names it."""
    df_out = BdiFlexibleOptionsReader(_DATE).read()

    assert not [str_col for str_col in df_out.columns if str_col.startswith("Unnamed")]
    assert BDI_FLEXIBLE_OPTIONS.tuple_required[-1] == "AVRG_PRICE"


def test_an_unnamed_value_is_an_error_not_a_silent_drop(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real value in the position no column names fails loudly instead of vanishing."""
    _install_download(
        monkeypatch,
        dict_pages={
            1: [
                ["A1MD4", "Compra", _CALL_EQUITY, "2027-01-11T00:00:00", 4, 466072, 15.5, 331.7, 7]
            ]
        },
    )

    with pytest.raises(ValueError, match="unnamed tail"):
        BdiFlexibleOptionsReader(_DATE).read()


@pytest.mark.usefixtures("_patch_download")
def test_field_names_are_kept_as_the_source_sends_them() -> None:
    """No column is renamed: they follow the source's own identifiers."""
    df_out = BdiFlexibleOptionsReader(_DATE).read()

    assert BdiFlexibleOptionsReader.dict_field_renames is None
    assert {"OPTION_NEG", "AVRG_PREMIUM", "AVRG_PRICE"} <= set(df_out.columns)
    assert not [str_col for str_col in df_out.columns if str_col.startswith("INFERIDO_")]


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiFlexibleOptionsReader(_DATE).read()
    set_provenance = set(BDI_FLEXIBLE_OPTIONS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiFlexibleOptionsReader.dict_dtypes)
        | set(BdiFlexibleOptionsReader.list_decimal_cols)
        | set(BdiFlexibleOptionsReader.list_date_cols)
    )

    assert set_source_cols == set_declared


def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday (2026-11-20) or weekend (2026-12-05) returns no rows; the contract still holds."""
    _install_download(monkeypatch, dict_pages={})

    df_out = BdiFlexibleOptionsReader(date(2026, 11, 20)).read()

    assert isinstance(df_out, pd.DataFrame)
    assert df_out.empty
    assert list(df_out.columns[:8]) == list(BDI_FLEXIBLE_OPTIONS.tuple_required)


@pytest.mark.usefixtures("_patch_download")
def test_the_contract_is_full_column() -> None:
    """The contract pins the complete header, so the drift job flags a column B3 adds."""
    assert BDI_FLEXIBLE_OPTIONS.bool_full_column is True
    assert len(BDI_FLEXIBLE_OPTIONS.tuple_required) == len(_COLUMNS)


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key and the first page URL."""
    df_out = BdiFlexibleOptionsReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_flexible_options").all()
    assert "/FlexibleOptions/2026-12-09/2026-12-09/1/1000" in df_out["url"].iloc[0]


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiFlexibleOptionsReader is BdiFlexibleOptionsReader
    assert "BdiFlexibleOptionsReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiFlexibleOptionsReader")


def test_a_missing_source_column_raises_and_an_added_one_flows_through(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A vanished column breaks the contract; an added one is drift-job territory, not an error."""
    from opendata_b3._internal.utils.tabular_reader import ContractError  # noqa: PLC0415

    def _serve(list_header: list[str], *, list_rows: list[list[object]]) -> None:
        def _fake(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
            list_page = list_rows if _requested_page(str_url) == 1 else []
            dict_table = {"columns": [{"name": s} for s in list_header], "values": list_page}
            path_dest.parent.mkdir(parents=True, exist_ok=True)
            path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
            return path_dest

        monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)

    _serve(_COLUMNS[:-1], list_rows=[[*row[:7], None] for row in _ROWS])
    with pytest.raises(ContractError):
        BdiFlexibleOptionsReader(_DATE).read()

    _serve([*_COLUMNS, "NewField"], list_rows=_ROWS)
    assert "NEW_FIELD" in BdiFlexibleOptionsReader(_DATE).read().columns
