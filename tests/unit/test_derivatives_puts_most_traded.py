"""Unit tests for the BDI most traded put options reader (``OptionsSelling``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against the rows of a live
response (session 2026-12-10). The excerpt keeps the source's irregularities: each row carries a
sixth value with no column, the expiry is a timestamp and the share has 15 digits.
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
from opendata_b3._internal.config.contracts import BDI_DERIVATIVES_PUTS_MOST_TRADED
from opendata_b3.daily_bulletin import BdiDerivativesPutsMostTradedReader


_DATE = date(2026, 12, 10)
_COLUMNS = ["TckrSymb", "DueDate", "ExerPric", "VlmTradedDay", "Part"]
_RAW_ROWS = (
    '[["BOVVX182W2","2026-12-11T20:59:59",182,99630,8.740245987986473,null],'
    '["VALEM691","2027-01-15T20:59:59",67.39,39405.451,3.4569239687598867,null],'
    '["BOVVM173W1","2027-01-08T20:59:59",173,37980,3.3318733576606063,null],'
    '["BOVVX180W2","2026-12-11T20:59:59",180,36560,3.207300946710684,null],'
    '["IBOVO178","2027-03-17T20:59:59",178000,33479.7,2.937075314704313,null]]'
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
    return BdiDerivativesPutsMostTradedReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's OptionsSelling table for the requested session."""
    str_url = BdiDerivativesPutsMostTradedReader(_DATE).build_url(1)
    assert "/OptionsSelling/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's OptionsSelling table for the requested session."""
    str_url = BdiDerivativesPutsMostTradedReader(_DATE).build_url(1)
    assert "/2026-12-10/2026-12-10/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiDerivativesPutsMostTradedReader.int_max_pages == 1


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """Five rows, five distinct tickers — the echoed pages are never requested."""
    assert len(df_out) == 5


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """Five rows, five distinct tickers — the echoed pages are never requested."""
    assert not df_out.duplicated(["TCKR_SYMB"]).any()


@pytest.mark.parametrize("str_col", BDI_DERIVATIVES_PUTS_MOST_TRADED.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the five source columns, the sixth unnamed value dropped."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the five source columns, the sixth unnamed value dropped."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_keeps_the_due_date_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the five source columns, the sixth unnamed value dropped."""
    assert df_out["DUE_DATE"].iloc[0] == date(2026, 12, 11)


def test_read_returns_a_plain_date_not_a_timestamp(df_out: pd.DataFrame) -> None:
    """The frame carries the five source columns, the sixth unnamed value dropped."""
    assert type(df_out["DUE_DATE"].iloc[0]) is date


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DERIVATIVES_PUTS_MOST_TRADED.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDerivativesPutsMostTradedReader.dict_dtypes)
        | set(BdiDerivativesPutsMostTradedReader.list_date_cols)
        | set(BdiDerivativesPutsMostTradedReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_exercise_price_is_exact(df_out: pd.DataFrame) -> None:
    """Strike, volume and share equal the source's printed digits — no binary-float noise."""
    sr_first = df_out.iloc[1]
    assert sr_first["EXER_PRIC"] == Decimal("67.39")


def test_traded_volume_is_exact(df_out: pd.DataFrame) -> None:
    """Strike, volume and share equal the source's printed digits — no binary-float noise."""
    sr_first = df_out.iloc[1]
    assert sr_first["VLM_TRADED_DAY"] == Decimal("39405.451")


def test_share_keeps_every_source_digit(df_out: pd.DataFrame) -> None:
    """Strike, volume and share equal the source's printed digits — no binary-float noise."""
    sr_first = df_out.iloc[1]
    assert sr_first["PART"] == Decimal("3.4569239687598867")


def test_read_returns_part_as_decimals(df_out: pd.DataFrame) -> None:
    """Strike, volume and share equal the source's printed digits — no binary-float noise."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["PART"])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_derivatives_puts_most_traded").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert daily_bulletin.BdiDerivativesPutsMostTradedReader is BdiDerivativesPutsMostTradedReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiDerivativesPutsMostTradedReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiDerivativesPutsMostTradedReader")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_exer_pric_text_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXXA100","2026-12-18T20:59:59",64.50,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesPutsMostTradedReader(_DATE).read()
    assert str(df_out["EXER_PRIC"].iloc[0]) == "64.50"


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_exer_pric_exponent_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXXA100","2026-12-18T20:59:59",64.50,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesPutsMostTradedReader(_DATE).read()
    assert df_out["EXER_PRIC"].iloc[0].as_tuple().exponent == -2


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_vlm_traded_day_exponent_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXXA100","2026-12-18T20:59:59",64.50,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesPutsMostTradedReader(_DATE).read()
    assert df_out["VLM_TRADED_DAY"].iloc[0].as_tuple().exponent == -2


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_part_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["XXXXA100","2026-12-18T20:59:59",64.50,1.10,0.123456789012345678,null]]',
    )
    df_out = BdiDerivativesPutsMostTradedReader(_DATE).read()
    assert df_out["PART"].iloc[0] == Decimal("0.123456789012345678")
