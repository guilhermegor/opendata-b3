"""Unit tests for the BDI OTC registration without CCP reader (``OTCRegistrationWCCP``).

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
from opendata_b3._internal.config.contracts import BDI_OTC_REGISTRATION_WCCP
from opendata_b3.daily_bulletin import BdiOtcRegistrationWccpReader


_DATE = date(2026, 12, 7)
# Header exactly as the API sends it.
_COLUMNS = ["TckrSymb", "TradQty", "FinancialVol"]
_ROWS = [
    ["BOX", 0, 0],
    ["Opção Flexível", 2058, 25746926317.54],
    ["Swap", 467, 4738347052.45],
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
def str_url_reader_targets_the_endpoint_in_one() -> str:
    """Arrange this case: a single, unsorted page, so the URL has no ``?sort=``.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiOtcRegistrationWccpReader(_DATE).build_url(1)


def test_reader_targets_the_endpoint_in_ending_in_otcregistrationwccp_2026_12_07(
    str_url_reader_targets_the_endpoint_in_one: str,
) -> None:
    """Reader targets the endpoint in ending in otcregistrationwccp 2026 12 07."""
    str_url = str_url_reader_targets_the_endpoint_in_one

    assert str_url.endswith("/OTCRegistrationWCCP/2026-12-07/2026-12-07/1/1000")


@pytest.mark.usefixtures("str_url_reader_targets_the_endpoint_in_one")
def test_reader_targets_the_endpoint_in_one_page_with_max_pages() -> None:
    """Reader targets the endpoint in one page with max pages."""
    assert BdiOtcRegistrationWccpReader.int_max_pages == 1


@pytest.mark.usefixtures("str_url_reader_targets_the_endpoint_in_one")
def test_reader_targets_the_endpoint_in_one_page_with_sort_unset() -> None:
    """Reader targets the endpoint in one page with sort unset."""
    assert BdiOtcRegistrationWccpReader.str_sort is None


@pytest.fixture
def arranged_read_returns_the_contract_columns_typed(_patch_download: None) -> tuple:
    """Arrange this case: the source columns arrive typed as declared, in the source order.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, int_n, as arranged.
    """
    df_out = BdiOtcRegistrationWccpReader(_DATE).read()
    int_n = len(BDI_OTC_REGISTRATION_WCCP.tuple_required)
    return df_out, int_n


def test_read_returns_all_3_rows(arranged_read_returns_the_contract_columns_typed: tuple) -> None:
    """Read returns all 3 rows."""
    df_out, _ = arranged_read_returns_the_contract_columns_typed

    assert len(df_out) == 3


def test_read_returns_the_contract_columns_in_order(
    arranged_read_returns_the_contract_columns_typed: tuple,
) -> None:
    """Read returns the contract columns in order."""
    df_out, int_n = arranged_read_returns_the_contract_columns_typed

    assert list(df_out.columns[:int_n]) == list(BDI_OTC_REGISTRATION_WCCP.tuple_required)


@pytest.mark.parametrize("str_col", BdiOtcRegistrationWccpReader.list_decimal_cols)
def test_read_returns_decimals_for_each_col(
    arranged_read_returns_the_contract_columns_typed: tuple, *, str_col: str
) -> None:
    """Read returns decimals for each col."""
    df_out, _ = arranged_read_returns_the_contract_columns_typed

    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col].dropna()), str_col


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange this case: decimals equal the source text, never a binary float.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiOtcRegistrationWccpReader(_DATE).read()


def test_values_are_exact_and_the_first_row_is_with_tckr_symb_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact and the first row is with tckr symb of the first row."""
    assert str(df_out["TCKR_SYMB"].iloc[0]) == "BOX"


def test_values_are_exact_and_the_first_row_is_with_financial_vol_of_the_first_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact and the first row is with financial vol of the first row."""
    assert str(df_out["FINANCIAL_VOL"].iloc[0]) == "0"


def test_values_are_exact_and_the_first_row_is_with_financial_vol_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Values are exact and the first row is with financial vol of the second row."""
    assert df_out["FINANCIAL_VOL"].iloc[1] == Decimal("25746926317.54")


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiOtcRegistrationWccpReader(_DATE).read()
    set_provenance = set(BDI_OTC_REGISTRATION_WCCP.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiOtcRegistrationWccpReader.dict_dtypes)
        | set(BdiOtcRegistrationWccpReader.list_date_cols or ())
        | set(BdiOtcRegistrationWccpReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.fixture
def df_empty(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    A holiday or weekend returns no rows, and the read still honours the contract.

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
    return BdiOtcRegistrationWccpReader(date(2026, 11, 20)).read()


def test_a_session_without_data_has_no_rows(df_empty: pd.DataFrame) -> None:
    """A session without data has no rows."""
    df_out = df_empty

    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(df_empty: pd.DataFrame) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_empty

    assert list(df_out.columns[: len(BDI_OTC_REGISTRATION_WCCP.tuple_required)]) == list(
        BDI_OTC_REGISTRATION_WCCP.tuple_required
    )


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_otc_registration_wccp").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert df_out["url"].iloc[0].endswith("/OTCRegistrationWCCP/2026-12-07/2026-12-07/1/1000")


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiOtcRegistrationWccpReader is BdiOtcRegistrationWccpReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiOtcRegistrationWccpReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiOtcRegistrationWccpReader")
