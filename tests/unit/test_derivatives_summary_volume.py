"""Unit tests for the BDI derivatives volume summary reader (``DailyAverageDerivatives2``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows of a live
response (session 2026-12-10). The excerpt keeps the source's irregularities: each row carries a
fifth value with no column, and the averages carry long fractional parts.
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
from opendata_b3._internal.config.contracts import BDI_DERIVATIVES_SUMMARY_VOLUME
from opendata_b3.daily_bulletin import BdiDerivativesSummaryVolumeReader


_DATE = date(2026, 12, 10)
_COLUMNS = ["TckrSymb", "TotalWithMinis", "TotalNoMinis", "ColOrder"]
_RAW_ROWS = (
    '[["Dia",63973050,43027928,1,null],'
    '["Mês",47647182.125,25503464.375,2,null],'
    '["Mês anterior",58798245.368421055,34171938.94736842,3,null],'
    '["Ano anterior",49163413.67460317,31961295.785714287,9,null]]'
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
    return BdiDerivativesSummaryVolumeReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's DailyAverageDerivatives2 table for the requested session."""
    str_url = BdiDerivativesSummaryVolumeReader(_DATE).build_url(1)
    assert "/DailyAverageDerivatives2/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's DailyAverageDerivatives2 table for the requested session."""
    str_url = BdiDerivativesSummaryVolumeReader(_DATE).build_url(1)
    assert "/2026-12-10/2026-12-10/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiDerivativesSummaryVolumeReader.int_max_pages == 1


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """Four rows, four distinct COL_ORDER values and period labels."""
    assert len(df_out) == 4


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """Four rows, four distinct COL_ORDER values and period labels."""
    assert not df_out.duplicated(["COL_ORDER"]).any()


def test_read_keeps_the_source_row_order(df_out: pd.DataFrame) -> None:
    """Four rows, four distinct COL_ORDER values and period labels."""
    assert list(df_out["TCKR_SYMB"]) == ["Dia", "Mês", "Mês anterior", "Ano anterior"]


@pytest.mark.parametrize("str_col", BDI_DERIVATIVES_SUMMARY_VOLUME.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the four source columns, the fifth unnamed value dropped."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the four source columns, the fifth unnamed value dropped."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_col_order_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the four source columns, the fifth unnamed value dropped."""
    assert str(df_out["COL_ORDER"].dtype) == "Int64"


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DERIVATIVES_SUMMARY_VOLUME.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDerivativesSummaryVolumeReader.dict_dtypes)
        | set(BdiDerivativesSummaryVolumeReader.list_date_cols or ())
        | set(BdiDerivativesSummaryVolumeReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_read_keeps_the_total_no_minis_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Totals equal the source's printed digits as Decimal, averages included."""
    assert df_out["TOTAL_NO_MINIS"].iloc[0] == Decimal("43027928")


def test_read_keeps_the_total_with_minis_value_of_row_2(df_out: pd.DataFrame) -> None:
    """Totals equal the source's printed digits as Decimal, averages included."""
    assert df_out["TOTAL_WITH_MINIS"].iloc[2] == Decimal("58798245.368421055")


def test_read_keeps_the_total_no_minis_value_of_row_3(df_out: pd.DataFrame) -> None:
    """Totals equal the source's printed digits as Decimal, averages included."""
    assert df_out["TOTAL_NO_MINIS"].iloc[3] == Decimal("31961295.785714287")


def test_read_returns_total_with_minis_as_decimals(df_out: pd.DataFrame) -> None:
    """Totals equal the source's printed digits as Decimal, averages included."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["TOTAL_WITH_MINIS"])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_derivatives_summary_volume").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert daily_bulletin.BdiDerivativesSummaryVolumeReader is BdiDerivativesSummaryVolumeReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiDerivativesSummaryVolumeReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiDerivativesSummaryVolumeReader")


@pytest.mark.usefixtures("_patch_download")
def test_source_text_keeps_a_trailing_zero(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["Dia",10.50,0.123456789012345678,1,null]]',
    )
    df_out = BdiDerivativesSummaryVolumeReader(_DATE).read()
    assert str(df_out["TOTAL_WITH_MINIS"].iloc[0]) == "10.50"


@pytest.mark.usefixtures("_patch_download")
def test_source_text_keeps_the_trailing_zero_exponent(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["Dia",10.50,0.123456789012345678,1,null]]',
    )
    df_out = BdiDerivativesSummaryVolumeReader(_DATE).read()
    assert df_out["TOTAL_WITH_MINIS"].iloc[0].as_tuple().exponent == -2


@pytest.mark.usefixtures("_patch_download")
def test_source_text_keeps_18_significant_digits(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["Dia",10.50,0.123456789012345678,1,null]]',
    )
    df_out = BdiDerivativesSummaryVolumeReader(_DATE).read()
    assert df_out["TOTAL_NO_MINIS"].iloc[0] == Decimal("0.123456789012345678")
