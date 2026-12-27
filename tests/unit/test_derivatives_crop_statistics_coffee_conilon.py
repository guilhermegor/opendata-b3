"""Unit tests for the BDI approved Conilon coffee lots reader (``CNLHarvestCoffeApprov``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against the row of a live
response (session 2026-12-09). The excerpt keeps the source's irregularity: each row carries a
ninth value with no column.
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
from opendata_b3._internal.config.contracts import BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON
from opendata_b3.daily_bulletin import BdiDerivativesCropStatisticsCoffeeConilonReader


_DATE = date(2026, 12, 9)
_COLUMNS = ["TckrSymb", "Tota", "Agio", "Base", "DesAgio", "NonStandard", "Total", "Perce"]
_LIVE_ROWS = '[["2026/2027",20,0,0,20,0,20,100,null]]'
# Synthetic: the live share is the integer 100, which cannot tell source text from a float
# round-trip; "33.30" can (a float would print 33.3, exponent -1).
_TRAILING_ZERO_ROWS = '[["2026/2027",20,0,0,20,0,20,33.30,null]]'


def _patch(monkeypatch: pytest.MonkeyPatch, *, str_rows: str) -> None:
    """Serve ``str_rows`` for every page number.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    str_rows : str
        The JSON text of the ``values`` array.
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
            f'{{"table": {{"columns": {str_columns}, "values": {str_rows}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the live row.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    """
    _patch(monkeypatch, str_rows=_LIVE_ROWS)


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's CNLHarvestCoffeApprov table for the requested session."""
    str_url = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).build_url(1)
    assert "/CNLHarvestCoffeApprov/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's CNLHarvestCoffeApprov table for the requested session."""
    str_url = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).build_url(1)
    assert "/2026-12-09/2026-12-09/" in str_url


def test_pagination_is_declared_on_the_reader() -> None:
    """The one-page pagination mode is declared on the class itself."""
    assert "int_max_pages" in vars(BdiDerivativesCropStatisticsCoffeeConilonReader)


def test_reader_is_declared_single_page() -> None:
    """The one-page pagination mode is declared on the class itself."""
    assert BdiDerivativesCropStatisticsCoffeeConilonReader.int_max_pages == 1


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """One row, one crop, no duplicated sort key."""
    assert len(df_out) == 1


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """One row, one crop, no duplicated sort key."""
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.parametrize("str_col", BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON.output_columns)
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
    assert df_out["TOTA"].iloc[0] == 20


def test_read_keeps_the_des_agio_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    assert df_out["DES_AGIO"].iloc[0] == 20


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDerivativesCropStatisticsCoffeeConilonReader.dict_dtypes)
        | set(BdiDerivativesCropStatisticsCoffeeConilonReader.list_date_cols)
        | set(BdiDerivativesCropStatisticsCoffeeConilonReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_read_keeps_the_perce_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The live share is an exact Decimal."""
    assert df_out["PERCE"].iloc[0] == Decimal("100")


def test_read_returns_perce_as_decimals(df_out: pd.DataFrame) -> None:
    """The live share is an exact Decimal."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PERCE"])


def test_share_keeps_its_value(monkeypatch: pytest.MonkeyPatch) -> None:
    """``33.30`` keeps exponent -2; a float round-trip would give ``33.3`` (exponent -1)."""
    _patch(monkeypatch, str_rows=_TRAILING_ZERO_ROWS)
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()
    cls_share = df_out["PERCE"].iloc[0]
    assert cls_share == Decimal("33.30")


def test_share_keeps_its_trailing_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """``33.30`` keeps exponent -2; a float round-trip would give ``33.3`` (exponent -1)."""
    _patch(monkeypatch, str_rows=_TRAILING_ZERO_ROWS)
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()
    cls_share = df_out["PERCE"].iloc[0]
    assert cls_share.as_tuple().exponent == -2


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_derivatives_crop_statistics_coffee_conilon").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert (
        daily_bulletin.BdiDerivativesCropStatisticsCoffeeConilonReader
        is BdiDerivativesCropStatisticsCoffeeConilonReader
    )


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiDerivativesCropStatisticsCoffeeConilonReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiDerivativesCropStatisticsCoffeeConilonReader")
