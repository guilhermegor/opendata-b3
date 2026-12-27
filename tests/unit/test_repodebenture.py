"""Unit tests for the BDI debenture repurchase trades reader (``Repodebenture``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows excerpted from
a live response (session 2026-12-04). The excerpt keeps the source's irregularities: one
instrument trades twice for the same commitment date (``BATA11``), and ``FinancialValue`` mixes
integers (``19528886``) with decimals (``27990523.6``).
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
from opendata_b3._internal.config.contracts import BDI_REPODEBENTURE
from opendata_b3.daily_bulletin import BdiRepodebentureReader


_DATE = date(2026, 12, 4)
_TS = "2026-12-04T00:00:00"
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "NumberOfDealings",
    "QuantityTraded",
    "CommitmentDate",
    "Term",
    "FinancialValue",
]
_ROW_BATA_1 = [_TS, "BATA11", 1, 6840, "2026-12-07T00:00:00", 3, 7597977.45]
_ROW_BATA_2 = [_TS, "BATA11", 1, 25184, "2026-12-07T00:00:00", 3, 27990523.6]
_ROW_FLVY_INT = [_TS, "FLVY11", 4, 16867, "2027-01-18T00:00:00", 45, 19528886]
_ROW_FLVY_DEC = [_TS, "FLVY11", 1, 678, "2026-12-07T00:00:00", 3, 784999.39]
_ROW_PCHSE4 = [_TS, "PCHSE4", 1, 221545563, "2026-12-07T00:00:00", 3, 720874922.44]
_PAGES = {1: [_ROW_BATA_1, _ROW_BATA_2, _ROW_FLVY_INT], 2: [_ROW_FLVY_DEC, _ROW_PCHSE4]}


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as two pages and then an empty one, like the live endpoint.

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
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": _PAGES.get(int_page, []),
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def str_url_reader_targets_the_repodebenture_endpoint() -> str:
    """Arrange this case: the URL names B3's Repodebenture table for the requested session.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiRepodebentureReader(_DATE).build_url(1)


def test_reader_targets_the_repodebenture_endpoint_naming_repodebenture(
    str_url_reader_targets_the_repodebenture_endpoint: str,
) -> None:
    """Reader targets the repodebenture endpoint naming repodebenture."""
    str_url = str_url_reader_targets_the_repodebenture_endpoint

    assert "/Repodebenture/" in str_url


def test_reader_targets_the_repodebenture_endpoint_naming_2026_12_04_2026_12(
    str_url_reader_targets_the_repodebenture_endpoint: str,
) -> None:
    """Reader targets the repodebenture endpoint naming 2026 12 04 2026 12."""
    str_url = str_url_reader_targets_the_repodebenture_endpoint

    assert "/2026-12-04/2026-12-04/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The endpoint spans several pages, so the read must run until exhaustion."""
    assert BdiRepodebentureReader.int_max_pages is None


@pytest.fixture
def arranged_reader_sorts_by_every_column_but() -> tuple:
    """Arrange the case below.

    Rows are distinct, so sorting on all other columns leaves no tie to shift pages.

    Returns
    -------
    tuple
        list_sort, list_fields, as arranged.
    """
    list_sort = BdiRepodebentureReader.str_sort.split(",")
    list_fields = [str_col for str_col in _COLUMNS if str_col != "RptDt"]
    return list_sort, list_fields


def test_reader_sorts_by_every_column_but_the_report_date_checking_sorted_list_sort(
    arranged_reader_sorts_by_every_column_but: tuple,
) -> None:
    """Reader sorts by every column but the report date checking sorted list sort."""
    list_sort, list_fields = arranged_reader_sorts_by_every_column_but

    assert sorted(list_sort) == sorted(list_fields)


@pytest.mark.usefixtures("arranged_reader_sorts_by_every_column_but")
def test_reader_sorts_by_every_column_with_bdirepodebenturereader_date_build_url_2() -> None:
    """Reader sorts by every column with bdirepodebenturereader date build url 2."""
    assert (
        BdiRepodebentureReader(_DATE)
        .build_url(2)
        .endswith(f"/2/1000?sort={BdiRepodebentureReader.str_sort}")
    )


@pytest.fixture
def df_out(_patch_download: None) -> pd.DataFrame:
    """Arrange the case below.

    All pages are read; an instrument with two trades on one date keeps both rows.

    Parameters
    ----------
    _patch_download : None
        Requested for its setup.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return BdiRepodebentureReader(_DATE).read()


def test_read_concatenates_every_page_without_repeating_a_row_with_5_rows(
    df_out: pd.DataFrame,
) -> None:
    """Read concatenates every page without repeating a row with 5 rows."""
    assert len(df_out) == 5


def test_read_concatenates_every_page_without_with_not_df_out_duplicated_list(
    df_out: pd.DataFrame,
) -> None:
    """Read concatenates every page without with not df out duplicated list."""
    assert not df_out.duplicated(list(BDI_REPODEBENTURE.tuple_required)).any()


def test_read_concatenates_every_page_without_repeating_a_row_with_tckr_symb(
    df_out: pd.DataFrame,
) -> None:
    """Read concatenates every page without repeating a row with tckr symb."""
    assert (df_out["TCKR_SYMB"] == "BATA11").sum() == 2


@pytest.mark.parametrize("str_col", BDI_REPODEBENTURE.output_columns)
def test_read_returns_the_contract_columns_typed_checking_col_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns the contract columns typed checking col for each col."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb(df_out: pd.DataFrame) -> None:
    """Read types tckr symb."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


@pytest.mark.parametrize("str_col", ["NUMBER_OF_DEALINGS", "QUANTITY_TRADED", "TERM"])
def test_read_returns_the_contract_columns_typed_checking_str_df_out_for_each_col(
    df_out: pd.DataFrame, *, str_col: str
) -> None:
    """Read returns the contract columns typed checking str df out for each col."""
    assert str(df_out[str_col].dtype) == "Int64"


def test_read_returns_the_typed_rpt_dt_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed rpt dt of the first row."""
    assert df_out["RPT_DT"].iloc[0] == _DATE


def test_read_returns_the_typed_commitment_date_of_the_first_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed commitment date of the first row."""
    assert df_out["COMMITMENT_DATE"].iloc[0] == date(2026, 12, 7)


def test_read_returns_the_typed_commitment_date_of_the_third_row(df_out: pd.DataFrame) -> None:
    """Read returns the typed commitment date of the third row."""
    assert df_out["COMMITMENT_DATE"].iloc[2] == date(2027, 1, 18)


@pytest.mark.usefixtures("_patch_download")
def test_no_column_is_null() -> None:
    """The source populates all seven columns on every row."""
    df_out = BdiRepodebentureReader(_DATE).read()

    assert not df_out[list(BDI_REPODEBENTURE.tuple_required)].isna().any().any()


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiRepodebentureReader(_DATE).read()
    set_provenance = set(BDI_REPODEBENTURE.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiRepodebentureReader.dict_dtypes)
        | set(BdiRepodebentureReader.list_date_cols)
        | set(BdiRepodebentureReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


def test_financial_value_keeps_the_source_with_financial_value_of_the_second_row(
    df_out: pd.DataFrame,
) -> None:
    """Financial value keeps the source with financial value of the second row."""
    assert df_out["FINANCIAL_VALUE"].iloc[1] == Decimal("27990523.6")


def test_financial_value_keeps_the_source_text_with_financial_value_of_the_third_row(
    df_out: pd.DataFrame,
) -> None:
    """Financial value keeps the source text with financial value of the third row."""
    assert df_out["FINANCIAL_VALUE"].iloc[2] == Decimal(19528886)


def test_financial_value_keeps_the_source_with_decimal_values_in_financial_value(
    df_out: pd.DataFrame,
) -> None:
    """Financial value keeps the source with decimal values in financial value."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["FINANCIAL_VALUE"])


def test_financial_value_keeps_the_source_text_exactly_with_financial_value(
    df_out: pd.DataFrame,
) -> None:
    """Financial value keeps the source text exactly with financial value."""
    assert sum(df_out["FINANCIAL_VALUE"]) == Decimal("776777308.88")


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Read stamps this readers source key."""
    assert (df_out["source_key"] == "bdi_repodebenture").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Read stamps the page url."""
    assert df_out["url"].iloc[0].endswith(f"/1/1000?sort={BdiRepodebentureReader.str_sort}")


def test_the_section_exports_the_reader_class() -> None:
    """The section exports the reader class."""
    assert daily_bulletin.BdiRepodebentureReader is BdiRepodebentureReader


def test_the_section_lists_the_reader_in_all() -> None:
    """The section lists the reader in all."""
    assert "BdiRepodebentureReader" in daily_bulletin.__all__


def test_the_package_root_does_not_export_the_reader() -> None:
    """The package root does not export the reader."""
    assert not hasattr(opendata_b3, "BdiRepodebentureReader")
