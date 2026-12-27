"""Unit tests for the BDI type 4/5 coffee batch formation reader (``DistrionCoffeLocation``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows of a live
response (session 2026-12-09). The excerpt keeps the source's irregularities: each row carries a
ninth value with no column, ``BatchQuant`` is null on every row, and the share carries the
binary-float noise B3 prints (``14.000000000000002``).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import (
    BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_45_COFFEE,
)
from opendata_b3.daily_bulletin import BdiDerivativesProductionBatchFormation45CoffeeReader


_READER = BdiDerivativesProductionBatchFormation45CoffeeReader
_DATE = date(2026, 12, 9)
_COLUMNS = [
    "TckrSymb",
    "Agio",
    "Base",
    "DesAgio",
    "NonStandard",
    "Total",
    "Perce",
    "BatchQuant",
]
_LIVE_ROWS = (
    '[["MG - GUAXUPE - 30028 - COOP. REG. DE C",0,21,3,0,24,4,null,null],'
    '["SP - FRANCA - 30049 - ABC ARMAZ\\u00c9M BRA",0,0,75,0,75,14.000000000000002,null,null]]'
)
# The trailing zero (and so the exponent) survives only if the text is never a float.
_TRAILING_ZERO_ROWS = '[["MG - X - 1 - Y",0,1,2,0,3,7.10,null,null]]'


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Callable[[str], None]:
    """Return a setter that makes the download seam serve the given raw ``values`` text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.

    Returns
    -------
    Callable[[str], None]
        Call with the JSON text of ``values``; every page number gets the same body.
    """
    dict_state = {"rows": _LIVE_ROWS}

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
            f'{{"table": {{"columns": {str_columns}, "values": {dict_state["rows"]}}}}}',
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )

    def _set_rows(str_rows: str) -> None:
        dict_state["rows"] = str_rows

    return _set_rows


def test_reader_targets_the_distrion_coffe_location_endpoint() -> None:
    """The URL names B3's DistrionCoffeLocation table for the requested session."""
    str_url = _READER(_DATE).build_url(1)

    assert "/DistrionCoffeLocation/" in str_url
    assert "/2026-12-09/2026-12-09/" in str_url


def test_reader_is_declared_single_page() -> None:
    """Page 2 repeats page 1, so the pagination is declared, not inherited."""
    assert "int_max_pages" in vars(_READER)
    assert _READER.int_max_pages == 1


@pytest.mark.usefixtures("serve")
def test_read_returns_each_row_once_despite_the_echoing_endpoint() -> None:
    """Two rows, two distinct locations — the echoed pages are never requested."""
    df_out = _READER(_DATE).read()

    assert len(df_out) == 2
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.usefixtures("serve")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the eight source columns, the ninth unnamed value dropped."""
    df_out = _READER(_DATE).read()

    for str_col in BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_45_COFFEE.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert df_out["TCKR_SYMB"].iloc[1].endswith("ABC ARMAZÉM BRA")
    assert str(df_out["BASE"].dtype) == "Int64"
    assert df_out["DES_AGIO"].iloc[1] == 75


@pytest.mark.usefixtures("serve")
def test_all_null_batch_quant_is_kept_not_dropped() -> None:
    """The source column is null on every row; it stays, typed, rather than being dropped."""
    df_out = _READER(_DATE).read()

    assert "BATCH_QUANT" in df_out.columns
    assert str(df_out["BATCH_QUANT"].dtype) == "Int64"
    assert df_out["BATCH_QUANT"].isna().all()


@pytest.mark.usefixtures("serve")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = _READER(_DATE).read()
    set_provenance = set(BDI_DERIVATIVES_PRODUCTION_BATCH_FORMATION_45_COFFEE.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(_READER.dict_dtypes) | set(_READER.list_date_cols) | set(_READER.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("serve")
def test_share_keeps_the_source_text_exactly() -> None:
    """The share equals the source's printed digits, noise included — never re-rounded."""
    df_out = _READER(_DATE).read()

    assert df_out["PERCE"].iloc[0] == Decimal("4")
    assert df_out["PERCE"].iloc[1] == Decimal("14.000000000000002")
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PERCE"])


def test_share_trailing_zero_proves_text_not_float(serve: Callable) -> None:
    """``7.10`` keeps its exponent: a float round-trip would collapse it to ``7.1``."""
    serve(_TRAILING_ZERO_ROWS)
    cls_share = _READER(_DATE).read()["PERCE"].iloc[0]

    assert cls_share == Decimal("7.10")
    assert cls_share.as_tuple().exponent == -2


@pytest.mark.usefixtures("serve")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = _READER(_DATE).read()

    assert (df_out["source_key"] == "bdi_derivatives_production_batch_formation_45_coffee").all()


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiDerivativesProductionBatchFormation45CoffeeReader is _READER
    assert "BdiDerivativesProductionBatchFormation45CoffeeReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiDerivativesProductionBatchFormation45CoffeeReader")
