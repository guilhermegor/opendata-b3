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

import pytest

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


def test_reader_targets_the_cnl_harvest_coffe_approv_endpoint() -> None:
    """The URL names B3's CNLHarvestCoffeApprov table for the requested session."""
    str_url = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).build_url(1)

    assert "/CNLHarvestCoffeApprov/" in str_url
    assert "/2026-12-09/2026-12-09/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The one-page pagination mode is declared on the class itself."""
    assert "int_max_pages" in vars(BdiDerivativesCropStatisticsCoffeeConilonReader)
    assert BdiDerivativesCropStatisticsCoffeeConilonReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_each_row_once() -> None:
    """One row, one crop, no duplicated sort key."""
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()

    assert len(df_out) == 1
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()

    for str_col in BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["TOTA"].dtype) == "Int64"
    assert df_out["TOTA"].iloc[0] == 20
    assert df_out["DES_AGIO"].iloc[0] == 20


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()
    set_provenance = set(BDI_DERIVATIVES_CROP_STATISTICS_COFFEE_CONILON.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDerivativesCropStatisticsCoffeeConilonReader.dict_dtypes)
        | set(BdiDerivativesCropStatisticsCoffeeConilonReader.list_date_cols)
        | set(BdiDerivativesCropStatisticsCoffeeConilonReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_share_is_a_decimal() -> None:
    """The live share is an exact Decimal."""
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()

    assert df_out["PERCE"].iloc[0] == Decimal("100")
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PERCE"])


def test_share_keeps_the_source_text_including_trailing_zero(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``33.30`` keeps exponent -2; a float round-trip would give ``33.3`` (exponent -1)."""
    _patch(monkeypatch, str_rows=_TRAILING_ZERO_ROWS)

    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()

    cls_share = df_out["PERCE"].iloc[0]
    assert cls_share == Decimal("33.30")
    assert cls_share.as_tuple().exponent == -2


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiDerivativesCropStatisticsCoffeeConilonReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_derivatives_crop_statistics_coffee_conilon").all()


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert (
        daily_bulletin.BdiDerivativesCropStatisticsCoffeeConilonReader
        is BdiDerivativesCropStatisticsCoffeeConilonReader
    )
    assert "BdiDerivativesCropStatisticsCoffeeConilonReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiDerivativesCropStatisticsCoffeeConilonReader")
