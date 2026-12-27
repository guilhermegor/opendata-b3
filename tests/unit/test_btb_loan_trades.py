"""Unit tests for the BDI securities lending trades reader (``BTBTrade``).

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's **declarations** are
checked offline, against rows excerpted from a live response (session 2026-12-09). The excerpt
keeps the source's irregularities: rows carry one unnamed ``null`` position beyond the header,
the ``Seller`` / ``Buyer`` group headers are ``null`` and the rate carries binary noise
(``0.0055000000000000005``).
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
from opendata_b3._internal.config.contracts import BDI_BTB_LOAN_TRADES
from opendata_b3.daily_bulletin import BdiBtbLoanTradesReader


_DATE = date(2026, 12, 9)
_TS = "2026-12-09T00:00:00"
_COLUMNS = [
    "TckrSymb",
    "Quantity",
    "Rate",
    "TradeId",
    "MarketBTB",
    "EntryDate",
    "EntryTime",
    "EntrySeller",
    "EntrySellerNm",
    "EntryBuyer",
    "EntryBuyerNm",
    "UpdateAction",
    "TradeSessionId",
    "Seller",
    "Buyer",
]
_ROW_VALE = [
    "VALE3", 100, 0.0003, 121924147, "Balcão", _TS, "2026-12-09T08:48:12.34", "88",
    "CM CAPITAL MARKETS CORRETORA", "88", "CM CAPITAL MARKETS CORRETORA", "Novo (0)",
    "Regular (1)", None, None, None,
]  # fmt: skip
_ROW_BOVA = [
    "BOVA11", 867, 0.0055000000000000005, 121924148, "Balcão", _TS, "2026-12-09T08:48:13.257",
    "85", "BTG PACTUAL CTVM S/A", "85", "BTG PACTUAL CTVM S/A", "Novo (0)", "Regular (1)",
    None, None, None,
]  # fmt: skip
_ROW_PETR = [
    "PETR4", 3, 0.0022, 121924149, "Balcão", _TS, "2026-12-09T08:48:14.1", "85",
    "BTG PACTUAL CTVM S/A", "88", "CM CAPITAL MARKETS CORRETORA", "Novo (0)", "Regular (1)",
    None, None, None,
]  # fmt: skip
_PAGES = {1: [_ROW_VALE, _ROW_BOVA], 2: [_ROW_PETR]}


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt as two pages and then an empty one, like the live endpoint.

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
        int_page = int(str_url.split("?", maxsplit=1)[0].rsplit("/", 2)[1])
        dict_table = {
            "columns": [{"name": str_name} for str_name in _COLUMNS],
            "values": _PAGES.get(int_page, []),
        }
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return BdiBtbLoanTradesReader(_DATE).read()


def test_url_names_the_source_table() -> None:
    """The URL names B3's BTBTrade table for the requested session."""
    str_url = BdiBtbLoanTradesReader(_DATE).build_url(1)
    assert "/BTBTrade/" in str_url


def test_url_carries_the_session_date() -> None:
    """The URL names B3's BTBTrade table for the requested session."""
    str_url = BdiBtbLoanTradesReader(_DATE).build_url(1)
    assert "/2026-12-09/2026-12-09/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The endpoint spans many pages; the sort keeps page boundaries stable."""
    assert BdiBtbLoanTradesReader.int_max_pages is None


def test_page_url_carries_the_sort() -> None:
    """The endpoint spans many pages; the sort keeps page boundaries stable."""
    assert BdiBtbLoanTradesReader(_DATE).build_url(2).endswith("/2/1000?sort=TradeId")


def test_read_returns_every_fixture_row(df_out: pd.DataFrame) -> None:
    """All pages are read and every trade number appears once."""
    assert len(df_out) == 3


def test_read_repeats_no_row(df_out: pd.DataFrame) -> None:
    """All pages are read and every trade number appears once."""
    assert not df_out.duplicated("TRADE_ID").any()


@pytest.mark.parametrize("str_col", BDI_BTB_LOAN_TRADES.output_columns)
def test_read_returns_every_contract_column(df_out: pd.DataFrame, *, str_col: str) -> None:
    """The frame carries the contract's columns, typed as declared."""
    assert str_col in df_out.columns


def test_read_types_tckr_symb_as_string(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared."""
    assert str(df_out["TCKR_SYMB"].dtype) == "string"


def test_read_types_quantity_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared."""
    assert str(df_out["QUANTITY"].dtype) == "Int64"


def test_read_types_trade_id_as_int64(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared."""
    assert str(df_out["TRADE_ID"].dtype) == "Int64"


def test_read_keeps_the_entry_date_value_of_row_0(df_out: pd.DataFrame) -> None:
    """The frame carries the contract's columns, typed as declared."""
    assert df_out["ENTRY_DATE"].iloc[0] == _DATE


def test_read_leaves_seller_all_null(df_out: pd.DataFrame) -> None:
    """``SELLER`` and ``BUYER`` are table group headers: present, typed and empty."""
    assert df_out["SELLER"].isna().all()


def test_read_leaves_buyer_all_null(df_out: pd.DataFrame) -> None:
    """``SELLER`` and ``BUYER`` are table group headers: present, typed and empty."""
    assert df_out["BUYER"].isna().all()


def test_read_types_seller_as_string(df_out: pd.DataFrame) -> None:
    """``SELLER`` and ``BUYER`` are table group headers: present, typed and empty."""
    assert str(df_out["SELLER"].dtype) == "string"


def test_every_source_column_is_explicitly_typed(df_out: pd.DataFrame) -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    set_provenance = set(BDI_BTB_LOAN_TRADES.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiBtbLoanTradesReader.dict_dtypes)
        | set(BdiBtbLoanTradesReader.list_date_cols)
        | set(BdiBtbLoanTradesReader.list_decimal_cols)
    )
    assert set_source_cols == set_declared


def test_rate_keeps_every_source_digit(df_out: pd.DataFrame) -> None:
    """The rate equals the source's printed digits and is an exact ``Decimal``."""
    df_bova = df_out[df_out["TCKR_SYMB"] == "BOVA11"].iloc[0]
    assert df_bova["RATE"] == Decimal("0.0055000000000000005")


def test_read_returns_rate_as_decimals(df_out: pd.DataFrame) -> None:
    """The rate equals the source's printed digits and is an exact ``Decimal``."""
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["RATE"])


def test_read_stamps_this_readers_source_key(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert (df_out["source_key"] == "bdi_btb_loan_trades").all()


def test_read_stamps_the_page_url(df_out: pd.DataFrame) -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    assert df_out["url"].iloc[0].endswith("/1/1000?sort=TradeId")


def test_reader_is_the_section_export() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert daily_bulletin.BdiBtbLoanTradesReader is BdiBtbLoanTradesReader


def test_reader_is_listed_in_the_section_all() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert "BdiBtbLoanTradesReader" in daily_bulletin.__all__


def test_reader_is_not_exported_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export does not exist."""
    assert not hasattr(opendata_b3, "BdiBtbLoanTradesReader")
