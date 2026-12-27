"""Unit tests for the BDI securities-lending open positions reader.

The lifecycle itself is covered by ``test_base_bdi_reader``; what matters here is that this
reader **declares** the right things — endpoint, contract, dtypes, pagination mode — and that
its declarations actually produce a correct frame end to end, offline.

The fixture payload mirrors a **live** ``BTBLendingOpenPosition`` response: ten columns whose
codes (``RptDt``, ``DtRef``, ``TckrSymb`` …) are exactly what the JSON API returns, including
the two leading date columns the stpstone port dropped.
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
from opendata_b3._internal.config.contracts import BDI_BTB_LENDING_OPEN_POSITIONS
from opendata_b3.daily_bulletin import BdiBtbLendingOpenPositionsReader


_DATE = date(2025, 1, 2)


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve one page shaped like a live B3 BTBLendingOpenPosition payload.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    """
    dict_payload = {
        "table": {
            "columns": [
                {"name": "RptDt"},
                {"name": "DtRef"},
                {"name": "TckrSymb"},
                {"name": "ISIN"},
                {"name": "Company"},
                {"name": "Type"},
                {"name": "Market"},
                {"name": "StockBalance"},
                {"name": "AvgPric"},
                {"name": "Balance"},
            ],
            "values": [
                [
                    "2025-01-02T00:00:00",
                    "2025-01-02T00:00:00",
                    "PETR4",
                    "BRPETRACNPR6",
                    "PETROBRAS",
                    "PN",
                    "Registro",
                    1_250_000,
                    38.4712,
                    48_089_000.55,
                ],
                [
                    "2025-01-02T00:00:00",
                    "2025-01-02T00:00:00",
                    "VALE3",
                    "BRVALEACNOR0",
                    "VALE",
                    "ON",
                    "Neg. Eletrônica D+1",
                    980_000,
                    61.1900,
                    59_966_200.10,
                ],
            ],
        }
    }

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        dict_page = {"table": {**dict_payload["table"], "values": []}}
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(
            json.dumps(dict_payload if int_page == 1 else dict_page).encode("utf-8")
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiBtbLendingOpenPositionsReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's BTBLendingOpenPosition table for the requested session."""
    str_url = BdiBtbLendingOpenPositionsReader(_DATE).build_url(1)
    assert "/BTBLendingOpenPosition/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's BTBLendingOpenPosition table for the requested session."""
    str_url = BdiBtbLendingOpenPositionsReader(_DATE).build_url(1)
    assert "/2025-01-02/2025-01-02/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The table spans several pages, so it reads to exhaustion in a row-unique order.

    On 2026-12-04 it had 2 974 rows over three pages. Declared single-page, the reader returned
    only the first 1 000 and nothing warned the caller. B3's default sort is by ticker only, so
    the sort adds the market: ticker and market identify one row.
    """
    assert BdiBtbLendingOpenPositionsReader.int_max_pages is None


def test_reader_is_sorted_by_a_row_unique_key() -> None:
    """The table spans several pages, so it reads to exhaustion in a row-unique order.

    On 2026-12-04 it had 2 974 rows over three pages. Declared single-page, the reader returned
    only the first 1 000 and nothing warned the caller. B3's default sort is by ticker only, so
    the sort adds the market: ticker and market identify one row.
    """
    assert BdiBtbLendingOpenPositionsReader.str_sort == "TckrSymb,Market"


def test_page_url_carries_the_sort() -> None:
    """The table spans several pages, so it reads to exhaustion in a row-unique order.

    On 2026-12-04 it had 2 974 rows over three pages. Declared single-page, the reader returned
    only the first 1 000 and nothing warned the caller. B3's default sort is by ticker only, so
    the sort adds the market: ticker and market identify one row.
    """
    assert (
        BdiBtbLendingOpenPositionsReader(_DATE)
        .build_url(2)
        .endswith("/2/1000?sort=TckrSymb,Market")
    )


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert len(df_out) == 2


@pytest.mark.parametrize("str_col", BDI_BTB_LENDING_OPEN_POSITIONS.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_stock_balance_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert str(df_out["STOCK_BALANCE"].dtype) == "Int64"


def test_read_keeps_the_dt_ref_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert df_out["DT_REF"].iloc[0] == date(2025, 1, 2)


def test_read_keeps_the_rpt_dt_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert df_out["RPT_DT"].iloc[0] == date(2025, 1, 2)


def test_read_returns_avg_pric_as_decimals(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["AVG_PRIC"])


def test_read_returns_balance_as_decimals(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["BALANCE"])


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype.

    The contract lists only what a consumer depends on, so a source column outside it still
    passes through to the datalake. If it were absent from ``dict_dtypes`` / ``list_date_cols``
    / ``list_decimal_cols`` its type would be whatever pandas guessed from the first page's
    values, which can differ between sessions. Typing every source column — including the two
    date columns the stpstone port dropped — is what keeps the bronze schema stable across runs.
    """
    set_provenance = set(BDI_BTB_LENDING_OPEN_POSITIONS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiBtbLendingOpenPositionsReader.dict_dtypes)
        | set(BdiBtbLendingOpenPositionsReader.list_date_cols)
        | set(BdiBtbLendingOpenPositionsReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared, (
        "every column the source sends must be declared in "
        "dict_dtypes / list_date_cols / list_decimal_cols"
    )


def test_read_keeps_the_isin(df_out: pd.DataFrame) -> None:
    """Values land under the right names — the positional mapping is not scrambled."""
    dict_petr = df_out[df_out["TCKR_SYMB"] == "PETR4"].iloc[0]
    assert dict_petr["ISIN"] == "BRPETRACNPR6"


def test_read_keeps_the_stock_balance(df_out: pd.DataFrame) -> None:
    """Values land under the right names — the positional mapping is not scrambled."""
    dict_petr = df_out[df_out["TCKR_SYMB"] == "PETR4"].iloc[0]
    assert dict_petr["STOCK_BALANCE"] == 1_250_000


def test_read_keeps_the_balance_exact(df_out: pd.DataFrame) -> None:
    """Values land under the right names — the positional mapping is not scrambled."""
    dict_petr = df_out[df_out["TCKR_SYMB"] == "PETR4"].iloc[0]
    assert dict_petr["BALANCE"] == Decimal("48089000.55")


def test_read_keeps_the_avg_pric_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Average price and balance equal the source **exactly** — no tolerance, no drift.

    This is the assertion a ``float64`` column cannot pass. Parsed as a binary float, the
    source's exact decimal becomes a slightly different number: close enough to print
    correctly, wrong enough that summing a session's positions and reconciling against B3's
    published total misses by a hair, with nothing to point at. The equality here is exact —
    ``pytest.approx`` would defeat the purpose of the test.
    """
    assert df_out["AVG_PRIC"].iloc[0] == Decimal("38.4712")


def test_read_keeps_the_balance_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Average price and balance equal the source **exactly** — no tolerance, no drift.

    This is the assertion a ``float64`` column cannot pass. Parsed as a binary float, the
    source's exact decimal becomes a slightly different number: close enough to print
    correctly, wrong enough that summing a session's positions and reconciling against B3's
    published total misses by a hair, with nothing to point at. The equality here is exact —
    ``pytest.approx`` would defeat the purpose of the test.
    """
    assert df_out["BALANCE"].iloc[0] == Decimal("48089000.55")


def test_balances_sum_exactly(df_out: pd.DataFrame) -> None:
    """Average price and balance equal the source **exactly** — no tolerance, no drift.

    This is the assertion a ``float64`` column cannot pass. Parsed as a binary float, the
    source's exact decimal becomes a slightly different number: close enough to print
    correctly, wrong enough that summing a session's positions and reconciling against B3's
    published total misses by a hair, with nothing to point at. The equality here is exact —
    ``pytest.approx`` would defeat the purpose of the test.
    """
    assert sum(df_out["BALANCE"]) == Decimal("108055200.65")


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_btb_lending_open_positions").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert df_out["url"].iloc[0].endswith("/1/1000?sort=TckrSymb,Market")


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section — the flat root export was removed in 0.2.0.

    Inverted from the #122 contract by #163: the section path is now the only public one, so the
    root must NOT resolve the name (a re-export would quietly restore the flat surface).
    """
    assert daily_bulletin.BdiBtbLendingOpenPositionsReader is BdiBtbLendingOpenPositionsReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section — the flat root export was removed in 0.2.0.

    Inverted from the #122 contract by #163: the section path is now the only public one, so the
    root must NOT resolve the name (a re-export would quietly restore the flat surface).
    """
    assert "BdiBtbLendingOpenPositionsReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section — the flat root export was removed in 0.2.0.

    Inverted from the #122 contract by #163: the section path is now the only public one, so the
    root must NOT resolve the name (a re-export would quietly restore the flat surface).
    """
    assert not hasattr(opendata_b3, "BdiBtbLendingOpenPositionsReader")


def test_reader_is_not_listed_in_the_root_all() -> None:
    """A consumer imports from the macro-section — the flat root export was removed in 0.2.0.

    Inverted from the #122 contract by #163: the section path is now the only public one, so the
    root must NOT resolve the name (a re-export would quietly restore the flat surface).
    """
    assert "BdiBtbLendingOpenPositionsReader" not in opendata_b3.__all__
