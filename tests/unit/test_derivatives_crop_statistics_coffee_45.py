"""Unit tests for the BDI approved coffee lots 4/5 reader (``HarvestCoffeApprov``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against the rows of a live
response (session 2026-12-09). The excerpt keeps the source's irregularities: each row carries a
ninth value with no column, and the share keeps the source's three-decimal text.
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
from opendata_b3._internal.config.contracts import BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45
from opendata_b3.daily_bulletin import BdiDerivativesCropStatisticsCoffee45Reader


_DATE = date(2026, 12, 9)
_COLUMNS = ["TckrSymb", "Tota", "Agio", "Base", "DesAgio", "NonStandard", "Total", "Perce"]
_RAW_ROWS = (
    '[["2025/2026",931,0,100,73,0,173,18.582,null],["2026/2027",808,0,63,278,0,341,42.202,null]]'
)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live rows for every page number, as the real endpoint does.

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
        str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(
            f'{{"table": {{"columns": {str_columns}, "values": {_RAW_ROWS}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiDerivativesCropStatisticsCoffee45Reader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's HarvestCoffeApprov table for the requested session."""
    str_url = BdiDerivativesCropStatisticsCoffee45Reader(_DATE).build_url(1)
    assert "/HarvestCoffeApprov/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's HarvestCoffeApprov table for the requested session."""
    str_url = BdiDerivativesCropStatisticsCoffee45Reader(_DATE).build_url(1)
    assert "/2026-12-09/2026-12-09/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiDerivativesCropStatisticsCoffee45Reader.int_max_pages == 1


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """Two rows, two distinct crops — the echoed pages are never requested."""
    assert len(df_out) == 2


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """Two rows, two distinct crops — the echoed pages are never requested."""
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.parametrize("str_col", BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_tota_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    assert str(df_out["TOTA"].dtype) == "Int64"


def test_read_keeps_the_tota_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    assert df_out["TOTA"].iloc[0] == 931


def test_read_keeps_the_des_agio_value_of_row_1(df_out: pd.DataFrame) -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    assert df_out["DES_AGIO"].iloc[1] == 278


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_45.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDerivativesCropStatisticsCoffee45Reader.dict_dtypes)
        | set(BdiDerivativesCropStatisticsCoffee45Reader.list_date_cols)
        | set(BdiDerivativesCropStatisticsCoffee45Reader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_read_keeps_the_perce_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The share equals the source's printed digits — no binary-float noise."""
    assert df_out["PERCE"].iloc[0] == Decimal("18.582")


def test_read_keeps_the_perce_value_of_row_1(df_out: pd.DataFrame) -> None:
    """The share equals the source's printed digits — no binary-float noise."""
    assert df_out["PERCE"].iloc[1] == Decimal("42.202")


def test_read_returns_perce_as_decimals(df_out: pd.DataFrame) -> None:
    """The share equals the source's printed digits — no binary-float noise."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PERCE"])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_derivatives_crop_statistics_coffee_45").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert (
        daily_bulletin.BdiDerivativesCropStatisticsCoffee45Reader
        is BdiDerivativesCropStatisticsCoffee45Reader
    )


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiDerivativesCropStatisticsCoffee45Reader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiDerivativesCropStatisticsCoffee45Reader")
