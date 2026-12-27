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


@pytest.fixture
def str_url_reader_targets_the_endpoint_sorted_on() -> str:
    """Arrange this case: the URL names ``FlexibleOptions`` and sorts on all eight fields.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiFlexibleOptionsReader(_DATE).build_url(1)


def test_reader_targets_the_endpoint_sorted_naming_flexibleoptions_2026_12_09_2026(
    str_url_reader_targets_the_endpoint_sorted_on: str,
) -> None:
    """Reader targets the endpoint sorted naming flexibleoptions 2026 12 09 2026."""
    str_url = str_url_reader_targets_the_endpoint_sorted_on

    assert "/FlexibleOptions/2026-12-09/2026-12-09/1/1000" in str_url


def test_reader_targets_the_endpoint_ending_in_sort_bdiflexibleoptionsreader_str(
    str_url_reader_targets_the_endpoint_sorted_on: str,
) -> None:
    """Reader targets the endpoint ending in sort bdiflexibleoptionsreader str."""
    str_url = str_url_reader_targets_the_endpoint_sorted_on

    assert str_url.endswith("?sort=" + BdiFlexibleOptionsReader.str_sort)


@pytest.mark.usefixtures("str_url_reader_targets_the_endpoint_sorted_on")
def test_reader_targets_the_endpoint_checking_bdiflexibleoptionsreader_str_sort() -> None:
    """Reader targets the endpoint checking bdiflexibleoptionsreader str sort."""
    assert BdiFlexibleOptionsReader.str_sort.split(",") == _COLUMNS


@pytest.mark.usefixtures("str_url_reader_targets_the_endpoint_sorted_on")
def test_reader_targets_the_endpoint_sorted_on_every_column_with_max_pages_unset() -> None:
    """Reader targets the endpoint sorted on every column with max pages unset."""
    assert BdiFlexibleOptionsReader.int_max_pages is None


@pytest.fixture
def arranged_read_paginates_until_the_first_empty(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    A session over the page cap costs three requests: two pages, then the empty one.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        list_urls, df_out, as arranged.
    """
    list_urls: list[str] = []
    _install_download(monkeypatch, dict_pages={1: _ROWS[:4], 2: _ROWS[4:]}, list_urls=list_urls)
    df_out = BdiFlexibleOptionsReader(_DATE).read()
    return list_urls, df_out


def test_read_paginates_until_the_first_empty_page_counting_out(
    arranged_read_paginates_until_the_first_empty: tuple,
) -> None:
    """Read paginates until the first empty page counting out."""
    _, df_out = arranged_read_paginates_until_the_first_empty

    assert len(df_out) == len(_ROWS)


def test_read_paginates_until_the_first_empty_checking_requested_page_str_url_for(
    arranged_read_paginates_until_the_first_empty: tuple,
) -> None:
    """Read paginates until the first empty checking requested page str url for."""
    list_urls, _ = arranged_read_paginates_until_the_first_empty

    assert [_requested_page(str_url) for str_url in list_urls] == [1, 2, 3]


def test_read_paginates_until_the_first_empty_page_with_tckr_symb(
    arranged_read_paginates_until_the_first_empty: tuple,
) -> None:
    """Read paginates until the first empty page with tckr symb."""
    _, df_out = arranged_read_paginates_until_the_first_empty

    assert list(df_out["TCKR_SYMB"]) == [list_row[0] for list_row in _ROWS]


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: the eight source columns arrive typed as declared, in the source order.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiFlexibleOptionsReader(_DATE).read()


def test_read_returns_the_contract_columns_in_order(df_out: pd.DataFrame) -> None:
    """Read returns the contract columns in order."""
    assert list(df_out.columns[:8]) == list(BDI_FLEXIBLE_OPTIONS.tuple_required)


def test_read_returns_the_typed_tckr_symb_of_the_third_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed tckr symb of the third row."""
    assert df_out["TCKR_SYMB"].iloc[2] == "FBC"


def test_read_returns_the_typed_option_type_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed option type of the first row."""
    assert df_out["OPTION_TYPE"].iloc[0] == "Compra"


def test_read_returns_the_typed_option_neg_of_the_fourth_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed option neg of the fourth row."""
    assert df_out["OPTION_NEG"].iloc[3] == "Opção Flexível de Compra de Dólar"


def test_read_returns_the_typed_due_date_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed due date of the first row."""
    assert df_out["DUE_DATE"].iloc[0] == date(2027, 1, 11)


def test_read_types_nmbr_businesses(df_out: pd.DataFrame) -> None:
    """Read types nmbr businesses."""
    assert df_out["NMBR_BUSINESSES"].dtype.name == "Int64"


def test_read_returns_the_typed_national_vol_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed national vol of the first row."""
    assert df_out["NATIONAL_VOL"].iloc[0] == Decimal("466072")


def test_read_returns_the_typed_avrg_premium_of_the_fourth_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed avrg premium of the fourth row."""
    assert df_out["AVRG_PREMIUM"].iloc[3] == Decimal("0.5909")


def test_read_returns_the_typed_avrg_price_of_the_fifth_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed avrg price of the fifth row."""
    assert df_out["AVRG_PRICE"].iloc[4] == Decimal("791.4593137")


@pytest.mark.parametrize("str_col", ["NATIONAL_VOL", "AVRG_PREMIUM", "AVRG_PRICE"])
def test_read_returns_decimals_for_each_col(df_out: pd.DataFrame, *, str_col: str) -> None:
    """Read returns decimals for each col."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])


def test_fractional_prices_stay_exact_with_avrg_premium_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Fractional prices stay exact with avrg premium of the second row."""
    assert df_out["AVRG_PREMIUM"].iloc[1] == Decimal("9.3")


def test_fractional_prices_stay_exact_with_avrg_price_of_the_row_5_row(
    df_out: pd.DataFrame,
) -> None:
    """Fractional prices stay exact with avrg price of the row 5 row."""
    assert df_out["AVRG_PRICE"].iloc[5] == Decimal("150092.1052632")


def test_fractional_prices_stay_exact_with_avrg_premium_of_the_row_5_row(
    df_out: pd.DataFrame,
) -> None:
    """Fractional prices stay exact with avrg premium of the row 5 row."""
    assert df_out["AVRG_PREMIUM"].iloc[5] == Decimal("27932.7092")


def test_the_unnamed_null_tail_is_trimmed_not_published_with_not_str_col_for_str(
    df_out: pd.DataFrame,
) -> None:
    """The unnamed null tail is trimmed not published with not str col for str."""
    assert not [str_col for str_col in df_out.columns if str_col.startswith("Unnamed")]


@pytest.mark.usefixtures("df_out")
def test_the_unnamed_null_tail_is_checking_bdi_flexible_options_tuple_required() -> None:
    """The unnamed null tail is checking bdi flexible options tuple required."""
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


@pytest.mark.usefixtures("df_out")
def test_field_names_are_kept_as_the_source_sends_them_with_field_renames_unset() -> None:
    """Field names are kept as the source sends them with field renames unset."""
    assert BdiFlexibleOptionsReader.dict_field_renames is None


def test_field_names_are_kept_as_the_source_checking_option_neg_avrg_premium_avrg(
    df_out: pd.DataFrame,
) -> None:
    """Field names are kept as the source checking option neg avrg premium avrg."""
    assert {"OPTION_NEG", "AVRG_PREMIUM", "AVRG_PRICE"} <= set(df_out.columns)


def test_field_names_are_kept_as_the_source_sends_them_with_not_str_col_for_str(
    df_out: pd.DataFrame,
) -> None:
    """Field names are kept as the source sends them with not str col for str."""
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


@pytest.fixture
def df_out_a_session_without_data_is_an(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A holiday (2026-11-20) or weekend (2026-12-05) returns no rows; the contract still holds.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _install_download(monkeypatch, dict_pages={})
    return BdiFlexibleOptionsReader(date(2026, 11, 20)).read()


def test_a_session_without_data_is_still_a_frame(
    df_out_a_session_without_data_is_an: pd.DataFrame,
) -> None:
    """A session without data is still a frame."""
    df_out = df_out_a_session_without_data_is_an

    assert isinstance(df_out, pd.DataFrame)


def test_a_session_without_data_has_no_rows(
    df_out_a_session_without_data_is_an: pd.DataFrame,
) -> None:
    """A session without data has no rows."""
    df_out = df_out_a_session_without_data_is_an

    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(
    df_out_a_session_without_data_is_an: pd.DataFrame,
) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_out_a_session_without_data_is_an

    assert list(df_out.columns[:8]) == list(BDI_FLEXIBLE_OPTIONS.tuple_required)


@pytest.mark.usefixtures("_patch_download")
def test_the_contract_is_full_column_with_full_column_set() -> None:
    """The contract is full column with full column set."""
    assert BDI_FLEXIBLE_OPTIONS.bool_full_column is True


@pytest.mark.usefixtures("_patch_download")
def test_the_contract_is_full_column_counting_bdi_flexible_options_tuple() -> None:
    """The contract is full column counting bdi flexible options tuple."""
    assert len(BDI_FLEXIBLE_OPTIONS.tuple_required) == len(_COLUMNS)


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_flexible_options").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert "/FlexibleOptions/2026-12-09/2026-12-09/1/1000" in df_out["url"].iloc[0]


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiFlexibleOptionsReader is BdiFlexibleOptionsReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiFlexibleOptionsReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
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
