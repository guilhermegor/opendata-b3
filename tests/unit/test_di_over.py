"""Unit tests for the BDI DI over reader.

The fixture rows are excerpts of **live** ``DIover`` responses (queried 2026-12-07), irregularities
kept: the first column of ``TckrSymb`` is really the number of operations, whole numbers arrive
where decimals are usual (``0`` factor in 1986), and the volume carries cents in 2020.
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
from opendata_b3._internal.config.contracts import BDI_DI_OVER
from opendata_b3.daily_bulletin import BdiDiOverReader


_DATE = date(2026, 12, 4)
# Header exactly as the API sends it: the count is published under the field code TckrSymb.
_COLUMNS = ["RptDt", "TckrSymb", "FinancialVolume", "Average", "DailyFactor", "SelicRate"]
_ROWS = [
    ["2026-12-04T00:00:00", 4, 2997574, 13.65, 1.00050788, 13.65],
    ["2020-01-02T00:00:00", 9, 3545440.05, 4.4, 1.00017089, 4.4],
    ["1986-03-06T00:00:00", 0, 35, 24.52, 0, 0],
    # Real missing value: the volume is null on 2025-12-08..11, the rest of the row is intact.
    ["2025-12-08T00:00:00", 2, None, 14.9, 1.00055131, 14.9],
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
    return BdiDiOverReader(_DATE).read()


def test_url_targets_the_endpoint_page() -> None:
    """One row per session: a single, unsorted page, so the URL has no ``?sort=``."""
    str_url = BdiDiOverReader(_DATE).build_url(1)
    assert str_url.endswith("/DIover/2026-12-04/2026-12-04/1/1000")


def test_reader_is_declared_single_page() -> None:
    """One row per session: a single, unsorted page, so the URL has no ``?sort=``."""
    assert BdiDiOverReader.int_max_pages == 1


def test_reader_is_declared_unsorted() -> None:
    """One row per session: a single, unsorted page, so the URL has no ``?sort=``."""
    assert BdiDiOverReader.str_sort is None


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """The six source columns arrive typed as declared, in the source order."""
    assert len(df_out) == 4


def test_read_puts_the_contract_columns_first_in_order(df_out: pd.DataFrame) -> None:
    """The six source columns arrive typed as declared, in the source order."""
    assert list(df_out.columns[:6]) == list(BDI_DI_OVER.tuple_required)


def test_read_keeps_the_rpt_dt_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The six source columns arrive typed as declared, in the source order."""
    assert df_out["RPT_DT"].iloc[0] == date(2026, 12, 4)


def test_read_types_nmbr_ops_as_int64(df_out: pd.DataFrame) -> None:
    """The six source columns arrive typed as declared, in the source order."""
    assert str(df_out["NMBR_OPS"].dtype) == "Int64"


@pytest.mark.parametrize("str_col", ["AVERAGE", "DAILY_FACTOR", "SELIC_RATE"])
def test_read_returns_decimal_columns_as_decimals(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The six source columns arrive typed as declared, in the source order."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col]), str_col


def test_count_is_not_published_as_a_ticker(df_out: pd.DataFrame) -> None:
    """The API's ``TckrSymb`` holds the number of operations and is renamed ``NMBR_OPS``."""
    assert "TCKR_SYMB" not in df_out.columns


def test_read_returns_the_operation_counts(df_out: pd.DataFrame) -> None:
    """The API's ``TckrSymb`` holds the number of operations and is renamed ``NMBR_OPS``."""
    assert df_out["NMBR_OPS"].tolist() == [4, 9, 0, 2]


def test_read_keeps_the_daily_factor_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, whole numbers and cents included."""
    assert df_out["DAILY_FACTOR"].iloc[0] == Decimal("1.00050788")


def test_read_keeps_the_financial_volume_value_of_row_1(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, whole numbers and cents included."""
    assert df_out["FINANCIAL_VOLUME"].iloc[1] == Decimal("3545440.05")


def test_read_keeps_the_financial_volume_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, whole numbers and cents included."""
    assert df_out["FINANCIAL_VOLUME"].iloc[0] == Decimal("2997574")


def test_read_keeps_the_daily_factor_value_of_row_2(df_out: pd.DataFrame) -> None:
    """Decimals equal the source text, whole numbers and cents included."""
    assert df_out["DAILY_FACTOR"].iloc[2] == Decimal("0")


def test_a_null_volume_is_missing(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    ser_row = df_out[df_out["RPT_DT"] == date(2025, 12, 8)].iloc[0]
    assert pd.isna(ser_row["FINANCIAL_VOLUME"])


def test_a_null_volume_row_keeps_its_operation_count(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    ser_row = df_out[df_out["RPT_DT"] == date(2025, 12, 8)].iloc[0]
    assert ser_row["NMBR_OPS"] == 2


def test_a_null_volume_row_keeps_its_average(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    ser_row = df_out[df_out["RPT_DT"] == date(2025, 12, 8)].iloc[0]
    assert ser_row["AVERAGE"] == Decimal("14.9")


def test_a_null_volume_row_keeps_its_daily_factor(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    ser_row = df_out[df_out["RPT_DT"] == date(2025, 12, 8)].iloc[0]
    assert ser_row["DAILY_FACTOR"] == Decimal("1.00055131")


def test_a_null_volume_row_keeps_its_selic_rate(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    ser_row = df_out[df_out["RPT_DT"] == date(2025, 12, 8)].iloc[0]
    assert ser_row["SELIC_RATE"] == Decimal("14.9")


def test_the_other_volumes_are_present(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    assert df_out["FINANCIAL_VOLUME"].notna().sum() == 3


def test_the_present_volumes_are_decimals(df_out: pd.DataFrame) -> None:
    """B3's null volume (2025-12-08..11) stays missing; the other columns keep their values.

    The glossary says a missing value shows as "-"; the live source sends JSON ``null``.
    """
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["FINANCIAL_VOLUME"].dropna())


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No source column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DI_OVER.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDiOverReader.dict_dtypes)
        | set(BdiDiOverReader.list_date_cols)
        | set(BdiDiOverReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_a_session_without_data_has_no_rows(monkeypatch: pytest.MonkeyPatch) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiDiOverReader(date(2026, 11, 20)).read()
    assert df_out.empty


def test_a_session_without_data_keeps_the_contract_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A holiday or weekend returns no rows, and the read still honours the contract."""
    _install_download(monkeypatch, list_rows=[])
    df_out = BdiDiOverReader(date(2026, 11, 20)).read()
    assert list(df_out.columns[:6]) == list(BDI_DI_OVER.tuple_required)


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the page URL."""
    assert (df_out["source_key"] == "bdi_di_over").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key and the page URL."""
    assert df_out["url"].iloc[0].endswith("/DIover/2026-12-04/2026-12-04/1/1000")


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert daily_bulletin.BdiDiOverReader is BdiDiOverReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert "BdiDiOverReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the section; the package root exports no readers."""
    assert not hasattr(opendata_b3, "BdiDiOverReader")
