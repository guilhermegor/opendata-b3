"""Unit tests for the BDI electronic forward reader.

The fixture rows are copied from **live** ``EletronicTerm`` responses (queried 2026-12-10),
irregularities kept: each row is one position **wider** than the five-column header (the extra
one always ``null``), the expiration is an ISO timestamp at midnight, and the ticker is the
constant text ``Termo de Taxa de Câmbio``, not an instrument code.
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
from opendata_b3._internal.config.contracts import BDI_ELETRONIC_TERM
from opendata_b3.daily_bulletin import BdiEletronicTermReader


_DATE = date(2026, 12, 9)
# Header exactly as the API sends it.
_COLUMNS = ["TckrSymb", "DueDate", "NmbrBusinesses", "NationalVol", "InternationalVol"]
# The 2026-12-09 session; each row is six positions wide against five columns.
_ROWS = [
    ["Termo de Taxa de Câmbio", "2027-03-11T00:00:00", 1, 5772600, 1015355, None],
    ["Termo de Taxa de Câmbio", "2027-03-15T00:00:00", 1, 2886300, 507678, None],
    ["Termo de Taxa de Câmbio", "2027-04-23T00:00:00", 1, 177746, 31264, None],
]


def _install_download(
    monkeypatch: pytest.MonkeyPatch,
    *,
    list_rows: list[list[object]],
    list_urls: list[str] | None = None,
    str_raw_body: str | None = None,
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
    str_raw_body : str, optional
        Raw JSON text served verbatim as page 1 (page 2 stays empty), to control number literals.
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
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": list_rows if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            str_raw_body
            if str_raw_body is not None and int_page == 1
            else json.dumps({"table": dict_table}),
            encoding="utf-8",
        )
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
    _install_download(monkeypatch, list_rows=_ROWS)


@pytest.fixture
def str_url_reader_targets_the_endpoint_sorted_on() -> str:
    """Arrange the case below.

    The URL names ``EletronicTerm`` and sorts on all five fields (the ticker is constant).

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiEletronicTermReader(_DATE).build_url(1)


def test_reader_targets_the_endpoint_sorted_on_naming_eletronicterm_2026_12_09_2026(
    str_url_reader_targets_the_endpoint_sorted_on: str,
) -> None:
    """Reader targets the endpoint sorted on naming eletronicterm 2026 12 09 2026."""
    str_url = str_url_reader_targets_the_endpoint_sorted_on

    assert "/EletronicTerm/2026-12-09/2026-12-09/1/1000" in str_url


def test_reader_targets_the_endpoint_ending_in_f_sort_bdieletronictermreader_str(
    str_url_reader_targets_the_endpoint_sorted_on: str,
) -> None:
    """Reader targets the endpoint ending in f sort bdieletronictermreader str."""
    str_url = str_url_reader_targets_the_endpoint_sorted_on

    assert str_url.endswith(f"?sort={BdiEletronicTermReader.str_sort}")


@pytest.mark.usefixtures("str_url_reader_targets_the_endpoint_sorted_on")
def test_reader_targets_the_endpoint_sorted_on_every_column_with_sort() -> None:
    """Reader targets the endpoint sorted on every column with sort."""
    assert BdiEletronicTermReader.str_sort == (
        "TckrSymb,DueDate,NmbrBusinesses,NationalVol,InternationalVol"
    )


@pytest.mark.usefixtures("str_url_reader_targets_the_endpoint_sorted_on")
def test_reader_targets_the_endpoint_sorted_on_every_column_with_max_pages_unset() -> None:
    """Reader targets the endpoint sorted on every column with max pages unset."""
    assert BdiEletronicTermReader.int_max_pages is None


@pytest.fixture
def arranged_read_stops_at_the_first_empty(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    A short session costs two requests: the page, then the empty page that ends it.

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
    _install_download(monkeypatch, list_rows=_ROWS, list_urls=list_urls)
    df_out = BdiEletronicTermReader(_DATE).read()
    return list_urls, df_out


def test_read_stops_at_the_first_empty_page_with_3_rows(
    arranged_read_stops_at_the_first_empty: tuple,
) -> None:
    """Read stops at the first empty page with 3 rows."""
    _, df_out = arranged_read_stops_at_the_first_empty

    assert len(df_out) == 3


def test_read_stops_at_the_first_empty_page_checking_str_url_split_0_rsplit(
    arranged_read_stops_at_the_first_empty: tuple,
) -> None:
    """Read stops at the first empty page checking str url split 0 rsplit."""
    list_urls, _ = arranged_read_stops_at_the_first_empty

    assert [str_url.split("?")[0].rsplit("/", 2)[1] for str_url in list_urls] == ["1", "2"]


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: the five source columns arrive typed as declared, in the source order.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiEletronicTermReader(_DATE).read()


def test_read_returns_the_contract_columns_in_order(df_out: pd.DataFrame) -> None:
    """Read returns the contract columns in order."""
    assert list(df_out.columns[:5]) == list(BDI_ELETRONIC_TERM.tuple_required)


def test_read_returns_the_typed_tckr_symb_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed tckr symb of the first row."""
    assert df_out["TCKR_SYMB"].iloc[0] == "Termo de Taxa de Câmbio"


def test_read_returns_the_typed_due_date_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed due date of the first row."""
    assert df_out["DUE_DATE"].iloc[0] == date(2027, 3, 11)


def test_read_types_nmbr_businesses(df_out: pd.DataFrame) -> None:
    """Read types nmbr businesses."""
    assert df_out["NMBR_BUSINESSES"].dtype.name == "Int64"


def test_read_returns_the_typed_national_vol_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed national vol of the first row."""
    assert df_out["NATIONAL_VOL"].iloc[0] == Decimal("5772600")


def test_read_returns_the_typed_international_vol_of_the_third_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed international vol of the third row."""
    assert df_out["INTERNATIONAL_VOL"].iloc[2] == Decimal("31264")


def test_read_returns_decimals_in_national_vol(df_out: pd.DataFrame) -> None:
    """Read returns decimals in national vol."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["NATIONAL_VOL"])


def test_read_returns_decimals_in_international_vol(df_out: pd.DataFrame) -> None:
    """Read returns decimals in international vol."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["INTERNATIONAL_VOL"])


@pytest.fixture
def df_empty(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A fractional volume equals its source text; these literals do not survive binary64.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    str_body = (
        '{"table": {"columns": [{"name": "TckrSymb"}, {"name": "DueDate"}, '
        '{"name": "NmbrBusinesses"}, {"name": "NationalVol"}, {"name": "InternationalVol"}], '
        '"values": [["Termo de Taxa de Câmbio", "2027-03-11T00:00:00", 1, '
        "12345678901234567.89, 0.1234567890123456789, null]]}}"
    )
    _install_download(monkeypatch, list_rows=[], str_raw_body=str_body)
    return BdiEletronicTermReader(_DATE).read()


def test_fractional_volumes_stay_exact_with_national_vol_of_the_first_row(
    df_empty: pd.DataFrame,
) -> None:
    """Fractional volumes stay exact with national vol of the first row."""
    df_out = df_empty

    assert df_out["NATIONAL_VOL"].iloc[0] == Decimal("12345678901234567.89")


def test_fractional_volumes_stay_exact_with_international_vol_of_the_first_row(
    df_empty: pd.DataFrame,
) -> None:
    """Fractional volumes stay exact with international vol of the first row."""
    df_out = df_empty

    assert df_out["INTERNATIONAL_VOL"].iloc[0] == Decimal("0.1234567890123456789")


@pytest.mark.usefixtures("_patch_download")
def test_the_unnamed_null_tail_is_trimmed_not_published() -> None:
    """The sixth position is dropped: it is always null, and no column names it."""
    df_out = BdiEletronicTermReader(_DATE).read()

    assert len(df_out.columns) == len(_COLUMNS) + len(BDI_ELETRONIC_TERM.PROVENANCE_COLUMNS)


def test_an_unnamed_value_is_an_error_not_a_silent_drop(monkeypatch: pytest.MonkeyPatch) -> None:
    """A real value in the position no column names fails loudly instead of vanishing."""
    _install_download(
        monkeypatch, list_rows=[["Termo de Taxa de Câmbio", "2027-03-11T00:00:00", 1, 1, 1, 7]]
    )

    with pytest.raises(ValueError, match="unnamed tail"):
        BdiEletronicTermReader(_DATE).read()


@pytest.mark.usefixtures("df_out")
def test_field_names_are_kept_as_the_source_sends_them_with_field_renames_unset() -> None:
    """Field names are kept as the source sends them with field renames unset."""
    assert BdiEletronicTermReader.dict_field_renames is None


def test_field_names_are_kept_as_the_checking_nmbr_businesses_national_vol(
    df_out: pd.DataFrame,
) -> None:
    """Field names are kept as the checking nmbr businesses national vol."""
    assert {"NMBR_BUSINESSES", "NATIONAL_VOL", "INTERNATIONAL_VOL"} <= set(df_out.columns)


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiEletronicTermReader(_DATE).read()
    set_provenance = set(BDI_ELETRONIC_TERM.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiEletronicTermReader.dict_dtypes)
        | set(BdiEletronicTermReader.list_decimal_cols)
        | set(BdiEletronicTermReader.list_date_cols)
    )

    assert set_source_cols == set_declared


@pytest.fixture
def df_empty_2(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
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
    _install_download(monkeypatch, list_rows=[])
    return BdiEletronicTermReader(date(2026, 11, 20)).read()


def test_a_session_without_data_is_still_a_frame(df_empty_2: pd.DataFrame) -> None:
    """A session without data is still a frame."""
    df_out = df_empty_2

    assert isinstance(df_out, pd.DataFrame)


def test_a_session_without_data_has_no_rows(df_empty_2: pd.DataFrame) -> None:
    """A session without data has no rows."""
    df_out = df_empty_2

    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(df_empty_2: pd.DataFrame) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_empty_2

    assert list(df_out.columns[:5]) == list(BDI_ELETRONIC_TERM.tuple_required)


def test_the_contract_is_full_column_with_full_column_set() -> None:
    """The contract is full column with full column set."""
    assert BDI_ELETRONIC_TERM.bool_full_column is True


def test_the_contract_is_full_column_counting_bdi_eletronic_term_tuple() -> None:
    """The contract is full column counting bdi eletronic term tuple."""
    assert len(BDI_ELETRONIC_TERM.tuple_required) == len(_COLUMNS)


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_eletronic_term").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert "/EletronicTerm/2026-12-09/2026-12-09/1/1000" in df_out["url"].iloc[0]


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiEletronicTermReader is BdiEletronicTermReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiEletronicTermReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiEletronicTermReader")
