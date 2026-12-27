"""Unit tests for the BDI cash-market greatest downsides reader (``InCashMarketBiggestLow``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows of a live
response (session 2026-12-10). The excerpt keeps the source's irregularity: each row carries a
fifth value with no column.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts import BDI_EQUITIES_GREATEST_DOWNSIDES
from opendata_b3.daily_bulletin import BdiEquitiesGreatestDownsidesReader


_DATE = date(2026, 12, 10)
_COLUMNS = ["TckrSymb", "Cod", "Price", "OscillationDesc"]
_RAW_ROWS = (
    '[["F2VR34","DRN",2.33,-29.17,null],'
    '["GFSA12","BNS ORD NM",0.05,-28.57,null],'
    '["HCST11","CI",31.4,-18.56,null],'
    '["XRXB34","DRN",4,-11.11,null]]'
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


def test_reader_targets_the_in_cash_market_biggest_low_endpoint() -> None:
    """The URL names B3's InCashMarketBiggestLow table for the requested session."""
    str_url = BdiEquitiesGreatestDownsidesReader(_DATE).build_url(1)

    assert "/InCashMarketBiggestLow/" in str_url
    assert "/2026-12-10/2026-12-10/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiEquitiesGreatestDownsidesReader.int_max_pages == 1


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_each_row_once_keyed_by_ticker() -> None:
    """Four rows, four distinct tickers."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()

    assert len(df_out) == 4
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the four source columns, the fifth unnamed value dropped."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()

    for str_col in BDI_EQUITIES_GREATEST_DOWNSIDES.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["COD"].dtype) == "string"


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()
    set_provenance = set(BDI_EQUITIES_GREATEST_DOWNSIDES.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiEquitiesGreatestDownsidesReader.dict_dtypes)
        | set(BdiEquitiesGreatestDownsidesReader.list_date_cols or ())
        | set(BdiEquitiesGreatestDownsidesReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_price_and_oscillation_are_exact_decimals() -> None:
    """Price and oscillation equal the source's printed digits as Decimal, sign kept."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()

    assert df_out["PRICE"].iloc[1] == Decimal("0.05")
    assert df_out["OSCILLATION_DESC"].iloc[0] == Decimal("-29.17")
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PRICE"])
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["OSCILLATION_DESC"])


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_equities_greatest_downsides").all()


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    import opendata_b3
    from opendata_b3 import daily_bulletin

    assert daily_bulletin.BdiEquitiesGreatestDownsidesReader is BdiEquitiesGreatestDownsidesReader
    assert "BdiEquitiesGreatestDownsidesReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiEquitiesGreatestDownsidesReader")


@pytest.mark.usefixtures("_patch_download")
def test_decimals_come_from_source_text_not_a_float_round_trip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["X","DRN",10.50,-0.123456789012345678,null]]',
    )
    df_out = BdiEquitiesGreatestDownsidesReader(_DATE).read()

    assert str(df_out["PRICE"].iloc[0]) == "10.50"
    assert df_out["PRICE"].iloc[0].as_tuple().exponent == -2
    assert df_out["OSCILLATION_DESC"].iloc[0] == Decimal("-0.123456789012345678")
