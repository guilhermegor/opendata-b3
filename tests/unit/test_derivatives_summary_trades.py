"""Unit tests for the BDI derivatives summary reader (``DerivativesOperation2``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows of a live
response (session 2026-12-10). The excerpt keeps the source's irregularities: each row carries an
eleventh value with no column, and subtotal rows have empty ticker, derivative and type.
"""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_DERIVATIVES_SUMMARY_TRADES
from opendata_b3.daily_bulletin import BdiDerivativesSummaryTradesReader


_DATE = __import__("datetime").date(2026, 12, 10)
_COLUMNS = [
    "TckrSymb",
    "Category",
    "Market",
    "Derivatives",
    "Tipo",
    "NmbrTradesDay",
    "NmbrCntrctsDay",
    "TotalVlmRS",
    "TotalVlmUS",
    "OrderCol",
]
_RAW_ROWS = (
    '[["BGI: BOI GORDO - FUTURO","PREGÃO ELETRÔNICO","COMMODITIES","BGI: BOI GORDO","FUTURO",'
    "3348,4925,645629554,111979595,1,null],"
    '["BGI: BOI GORDO - OPÇÃO DE COMPRA","PREGÃO ELETRÔNICO","COMMODITIES","BGI: BOI GORDO",'
    '"OPÇÃO DE COMPRA",7,140,271903,47159,2,null],'
    '["","SUBTOTAL PREGÃO ELETRÔNICO","COMMODITIES","","",'
    "13124,23263,1270678806,220429875,14,null],"
    '["","TOTAL GERAL SEM MÍNIS","TOTAL GERAL SEM MÍNIS","","",498882,43027928,'
    "6653859304713,1160339819116,116,null]]"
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
    return BdiDerivativesSummaryTradesReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's DerivativesOperation2 table for the requested session."""
    str_url = BdiDerivativesSummaryTradesReader(_DATE).build_url(1)
    assert "/DerivativesOperation2/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's DerivativesOperation2 table for the requested session."""
    str_url = BdiDerivativesSummaryTradesReader(_DATE).build_url(1)
    assert "/2026-12-10/2026-12-10/" in str_url


def test_reader_is_declared_single_page() -> None:
    """The endpoint echoes page 1 for any page number, so the read stops after one page."""
    assert BdiDerivativesSummaryTradesReader.int_max_pages == 1


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """Four rows, four distinct ORDER_COL values; the ticker is empty on totals."""
    assert len(df_out) == 4


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """Four rows, four distinct ORDER_COL values; the ticker is empty on totals."""
    assert not df_out.duplicated(["ORDER_COL"]).any()


@pytest.mark.parametrize("str_col", BDI_DERIVATIVES_SUMMARY_TRADES.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the ten source columns, the eleventh unnamed value dropped."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the ten source columns, the eleventh unnamed value dropped."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_order_col_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the ten source columns, the eleventh unnamed value dropped."""
    assert str(df_out["ORDER_COL"].dtype) == "Int64"


def test_read_types_nmbr_trades_day_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the ten source columns, the eleventh unnamed value dropped."""
    assert str(df_out["NMBR_TRADES_DAY"].dtype) == "Int64"


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_DERIVATIVES_SUMMARY_TRADES.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiDerivativesSummaryTradesReader.dict_dtypes)
        | set(BdiDerivativesSummaryTradesReader.list_date_cols or ())
        | set(BdiDerivativesSummaryTradesReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_read_keeps_the_total_vlm_rs_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Total volumes equal the source's printed digits as Decimal."""
    assert df_out["TOTAL_VLM_RS"].iloc[0] == Decimal("645629554")


def test_read_keeps_the_total_vlm_us_value_of_row_3(df_out: pd.DataFrame) -> None:
    """Total volumes equal the source's printed digits as Decimal."""
    assert df_out["TOTAL_VLM_US"].iloc[3] == Decimal("1160339819116")


def test_read_returns_total_vlm_rs_as_decimals(df_out: pd.DataFrame) -> None:
    """Total volumes equal the source's printed digits as Decimal."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["TOTAL_VLM_RS"])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_derivatives_summary_trades").all()


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert daily_bulletin.BdiDerivativesSummaryTradesReader is BdiDerivativesSummaryTradesReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiDerivativesSummaryTradesReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiDerivativesSummaryTradesReader")


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_total_vlm_rs_text_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["X","C","M","D","T",1,2,10.50,0.123456789012345678,1,null]]',
    )
    df_out = BdiDerivativesSummaryTradesReader(_DATE).read()
    assert str(df_out["TOTAL_VLM_RS"].iloc[0]) == "10.50"


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_total_vlm_rs_exponent_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["X","C","M","D","T",1,2,10.50,0.123456789012345678,1,null]]',
    )
    df_out = BdiDerivativesSummaryTradesReader(_DATE).read()
    assert df_out["TOTAL_VLM_RS"].iloc[0].as_tuple().exponent == -2


@pytest.mark.usefixtures("_patch_download")
def test_read_keeps_the_total_vlm_us_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """A trailing zero and 18 significant digits survive; a float round-trip would lose both."""
    monkeypatch.setattr(
        f"{__name__}._RAW_ROWS",
        '[["X","C","M","D","T",1,2,10.50,0.123456789012345678,1,null]]',
    )
    df_out = BdiDerivativesSummaryTradesReader(_DATE).read()
    assert df_out["TOTAL_VLM_US"].iloc[0] == Decimal("0.123456789012345678")
