"""Unit tests for the BDI repurchase dealings reader (``RepurchaseDealings``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows excerpted from
a live response (session 2026-11-11). The excerpt keeps the source's irregularities: the money
columns mix integers (``12000000``) with decimals (``521129.88``), and ``TckrSymb`` holds an
instrument type code, not a ticker.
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
from opendata_b3._internal.config.contracts import BDI_REPURCHASE_DEALINGS
from opendata_b3.daily_bulletin import BdiRepurchaseDealingsReader


_DATE = date(2026, 11, 11)
_TS = "2026-11-11T00:00:00"
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "AverageTerm",
    "AverageFinancial",
    "NumberOfDealings",
    "FinancialValue",
]
_ROWS = [
    [_TS, "CPR", 37, 12000000, 2, 24000000],
    [_TS, "CRA", 69, 521129.88, 537, 279846744.34],
    [_TS, "LCI", 61, 1243000, 1, 1243000],
    [_TS, "NC", 330, 3433442.23, 3, 10300326.69],
]


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as one page and then an empty one, like the live endpoint.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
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
            "values": _ROWS if int_page == 1 else [],
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def str_url_reader_targets_the_repurchase_dealings_endpoint() -> str:
    """Arrange this case: the URL names B3's RepurchaseDealings table for the requested session.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiRepurchaseDealingsReader(_DATE).build_url(1)


def test_reader_targets_the_repurchase_dealings_endpoint_naming_repurchasedealings(
    str_url_reader_targets_the_repurchase_dealings_endpoint: str,
) -> None:
    """Reader targets the repurchase dealings endpoint naming repurchasedealings."""
    str_url = str_url_reader_targets_the_repurchase_dealings_endpoint

    assert "/RepurchaseDealings/" in str_url


def test_reader_targets_the_repurchase_dealings_endpoint_naming_2026_11_11_2026_11(
    str_url_reader_targets_the_repurchase_dealings_endpoint: str,
) -> None:
    """Reader targets the repurchase dealings endpoint naming 2026 11 11 2026 11."""
    str_url = str_url_reader_targets_the_repurchase_dealings_endpoint

    assert "/2026-11-11/2026-11-11/" in str_url


def test_reader_is_declared_single_page_and_unsorted_with_max_pages() -> None:
    """Reader is declared single page and unsorted with max pages."""
    assert BdiRepurchaseDealingsReader.int_max_pages == 1


def test_reader_is_declared_single_page_and_unsorted_with_sort_unset() -> None:
    """Reader is declared single page and unsorted with sort unset."""
    assert BdiRepurchaseDealingsReader.str_sort is None


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    The frame carries the contract's columns, typed as declared, plus provenance.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiRepurchaseDealingsReader(_DATE).read()


def test_read_returns_all_4_rows(df_out: pd.DataFrame) -> None:
    """Read returns all 4 rows."""
    assert len(df_out) == 4


@pytest.mark.parametrize("str_col", BDI_REPURCHASE_DEALINGS.output_columns)
def test_read_returns_the_contract_columns_typed_checking_col_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns the contract columns typed checking col for each col."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb(df_out: pd.DataFrame) -> None:
    """Read types tckr symb."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_average_term(df_out: pd.DataFrame) -> None:
    """Read types average term."""
    assert str(df_out["AVERAGE_TERM"].dtype) == "Int64"


def test_read_types_number_of_dealings(df_out: pd.DataFrame) -> None:
    """Read types number of dealings."""
    assert str(df_out["NUMBER_OF_DEALINGS"].dtype) == "Int64"


def test_read_returns_the_typed_rpt_dt_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed rpt dt of the first row."""
    assert df_out["RPT_DT"].iloc[0] == _DATE


@pytest.mark.usefixtures("_patch_download")
def test_instrument_type_is_unique_per_session() -> None:
    """One row per instrument type and reference date."""
    df_out = BdiRepurchaseDealingsReader(_DATE).read()

    assert not df_out.duplicated(["RPT_DT", "TCKR_SYMB"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiRepurchaseDealingsReader(_DATE).read()
    set_provenance = set(BDI_REPURCHASE_DEALINGS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiRepurchaseDealingsReader.dict_dtypes)
        | set(BdiRepurchaseDealingsReader.list_date_cols)
        | set(BdiRepurchaseDealingsReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.fixture
def arranged_money_keeps_the_source_text_exactly(_patch_download: None) -> tuple:
    """Arrange the case below.

    Average and total financial value equal the source's printed digits, as ``Decimal``.

    Integer-valued money (``12000000``) and decimal money (``521129.88``) are both exact.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    tuple
        df_out, df_cra, as arranged.
    """
    df_out = BdiRepurchaseDealingsReader(_DATE).read()
    df_cra = df_out[df_out["TCKR_SYMB"] == "CRA"].iloc[0]
    return df_out, df_cra


def test_money_keeps_the_source_text_exactly_with_average_financial(
    arranged_money_keeps_the_source_text_exactly: tuple,
) -> None:
    """Money keeps the source text exactly with average financial."""
    _, df_cra = arranged_money_keeps_the_source_text_exactly

    assert df_cra["AVERAGE_FINANCIAL"] == Decimal("521129.88")


def test_money_keeps_the_source_text_exactly_with_financial_value(
    arranged_money_keeps_the_source_text_exactly: tuple,
) -> None:
    """Money keeps the source text exactly with financial value."""
    _, df_cra = arranged_money_keeps_the_source_text_exactly

    assert df_cra["FINANCIAL_VALUE"] == Decimal("279846744.34")


def test_money_keeps_the_source_text_exactly_with_average_financial_of_the_first_row(
    arranged_money_keeps_the_source_text_exactly: tuple,
) -> None:
    """Money keeps the source text exactly with average financial of the first row."""
    df_out, _ = arranged_money_keeps_the_source_text_exactly

    assert df_out["AVERAGE_FINANCIAL"].iloc[0] == Decimal("12000000")


def test_money_keeps_the_source_text_exactly_with_decimal_values_in_financial_value(
    arranged_money_keeps_the_source_text_exactly: tuple,
) -> None:
    """Money keeps the source text exactly with decimal values in financial value."""
    df_out, _ = arranged_money_keeps_the_source_text_exactly

    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["FINANCIAL_VALUE"])


def test_money_keeps_the_source_text_exactly_with_financial_value_2(
    arranged_money_keeps_the_source_text_exactly: tuple,
) -> None:
    """Money keeps the source text exactly with financial value 2."""
    df_out, _ = arranged_money_keeps_the_source_text_exactly

    assert sum(df_out["FINANCIAL_VALUE"]) == Decimal("315390071.03")


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_repurchase_dealings").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert df_out["url"].iloc[0].endswith("/RepurchaseDealings/2026-11-11/2026-11-11/1/1000")


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiRepurchaseDealingsReader is BdiRepurchaseDealingsReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiRepurchaseDealingsReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiRepurchaseDealingsReader")
