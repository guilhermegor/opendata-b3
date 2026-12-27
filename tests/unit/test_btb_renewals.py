"""Unit tests for the BDI securities lending renewals reader (``Renewals``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows excerpted from
a live response (session 2026-12-04), plus ``_ROW_C``, a synthetic row with values the source
uses (an integer amount, ``Manual``, ``Eletrônico D+1``). The source's irregularities are kept:
the group headers ``Borrower`` / ``Lender`` are ``null`` on every row, and the financial value
mixes integers and decimals.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_BTB_RENEWALS
from opendata_b3.daily_bulletin import BdiBtbRenewalsReader


_DATE = date(2026, 12, 4)
_TS = "2026-12-04T00:00:00"
_COLUMNS = [
    "DtRef",
    "TckrSymb",
    "AssetObjectISIN",
    "BTBContractQuantity",
    "BTBContractFinancialValue",
    "RemunerationRatePercent",
    "TradeNumber",
    "MarketType",
    "RenewalType",
    "LenderParticipantCode",
    "LenderParticipantName",
    "BorrowerParticipantCode",
    "BorrowerParticipantName",
    "Borrower",
    "Lender",
]
_XP = "XP INVESTIMENTOS CCTVM S/A."
_ROW_A = [
    _TS,
    "HCTR11",
    "BRHCTRCTF003",
    10,
    93.1,
    0.57,
    115870071,
    "Balcão",
    "Automática",
    3,
    _XP,
    3,
    _XP,
    None,
    None,
]
_ROW_B = [
    _TS,
    "HCTR11",
    "BRHCTRCTF003",
    3,
    27.93,
    0.57,
    115871078,
    "Balcão",
    "Automática",
    3,
    _XP,
    3,
    _XP,
    None,
    None,
]
_ROW_C = [
    _TS,
    "PETR4",
    "BRPETRACNPR6",
    100,
    3500,
    0.1,
    115871100,
    "Eletrônico D+1",
    "Manual",
    3,
    _XP,
    3,
    _XP,
    None,
    None,
]
_PAGES = {1: [_ROW_A, _ROW_B], 2: [_ROW_C]}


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


def test_reader_targets_the_renewals_endpoint() -> None:
    """The URL names B3's Renewals table for the requested session."""
    str_url = BdiBtbRenewalsReader(_DATE).build_url(1)

    assert "/Renewals/" in str_url
    assert "/2026-12-04/2026-12-04/" in str_url


def test_reader_is_declared_paginated_with_a_unique_sort() -> None:
    """The endpoint spans many pages; the trade number identifies one row."""
    assert BdiBtbRenewalsReader.int_max_pages is None
    assert BdiBtbRenewalsReader(_DATE).build_url(2).endswith("/2/1000?sort=TradeNumber")


@pytest.mark.usefixtures("_patch_download")
def test_read_concatenates_every_page_without_repeating_a_row() -> None:
    """All pages are read and every trade number appears once."""
    df_out = BdiBtbRenewalsReader(_DATE).read()

    assert len(df_out) == 3
    assert not df_out["TRADE_NUMBER"].duplicated().any()


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the contract's columns, typed as declared."""
    df_out = BdiBtbRenewalsReader(_DATE).read()

    for str_col in BDI_BTB_RENEWALS.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["BTBCONTRACT_QUANTITY"].dtype) == "Int64"
    assert str(df_out["TRADE_NUMBER"].dtype) == "Int64"
    assert df_out["DT_REF"].iloc[0] == _DATE


@pytest.mark.usefixtures("_patch_download")
def test_group_header_columns_are_all_null() -> None:
    """``BORROWER`` and ``LENDER`` are table group headers: present, typed and empty."""
    df_out = BdiBtbRenewalsReader(_DATE).read()

    assert df_out["BORROWER"].isna().all()
    assert df_out["LENDER"].isna().all()
    assert str(df_out["LENDER"].dtype) == "string"


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiBtbRenewalsReader(_DATE).read()
    set_provenance = set(BDI_BTB_RENEWALS.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiBtbRenewalsReader.dict_dtypes)
        | set(BdiBtbRenewalsReader.list_date_cols)
        | set(BdiBtbRenewalsReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_value_and_rate_keep_the_source_text_exactly() -> None:
    """Financial value and rate equal the source's printed digits, integers included."""
    df_out = BdiBtbRenewalsReader(_DATE).read()

    assert df_out["BTBCONTRACT_FINANCIAL_VALUE"].iloc[0] == Decimal("93.1")
    assert df_out["REMUNERATION_RATE_PERCENT"].iloc[0] == Decimal("0.57")
    assert all(isinstance(v, Decimal) for v in df_out["BTBCONTRACT_FINANCIAL_VALUE"])
    assert sum(df_out["BTBCONTRACT_FINANCIAL_VALUE"]) == Decimal("3621.03")


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiBtbRenewalsReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_btb_renewals").all()
    assert df_out["url"].iloc[0].endswith("/1/1000?sort=TradeNumber")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; there is no flat root export."""
    assert daily_bulletin.BdiBtbRenewalsReader is BdiBtbRenewalsReader
    assert "BdiBtbRenewalsReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiBtbRenewalsReader")
