"""Unit tests for the BDI registered securities lending reader (``BTBLoanBalance``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows excerpted from
a live response (session 2026-12-04). The excerpt keeps the source's irregularities: the two
group headers ``Dnr`` / ``Tkr`` are ``null`` on every row, floats carry binary noise
(``0.19949999999999998``) and ``BRLValue`` mixes integers and decimals.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_BTB_LOAN_BALANCE
from opendata_b3.daily_bulletin import BdiBtbLoanBalanceReader


_DATE = date(2026, 12, 4)
_TS = "2026-12-04T00:00:00"
_COLUMNS = [
    "RptDt",
    "DtRef",
    "TckrSymb",
    "ISIN",
    "Company",
    "Market",
    "QtyCtrctsDay",
    "ValCtrctsDay",
    "DnrMinRate",
    "DnrAvrgRate",
    "DnrMaxRate",
    "TkrMinRate",
    "TkrAvrgRate",
    "TkrMaxRate",
    "BRLValue",
    "Dnr",
    "Tkr",
]
_ROW_ETF = [
    _TS,
    _TS,
    "03BKETF11",
    "BR03BKCTF019",
    "GALAPAGOS TEVA ITBR TESOURO IPCA 3 ANOS FDO DE ÍND",
    "ETF Renda Fixa",
    0,
    0,
    0.002,
    0.002,
    0.002,
    0.002,
    0.002,
    0.002,
    0,
    None,
    None,
]  # noqa: E501
_ROW_A1AP = [
    _TS,
    _TS,
    "A1AP34",
    "BRA1APBDR001",
    "ADVANCE AUTO PARTS INC",
    "Registro",
    2,
    41,
    0.15,
    0.15,
    0.15,
    0.15,
    0.15,
    0.15,
    608.03,
    None,
    None,
]  # noqa: E501
_ROW_MBRF = [
    _TS,
    _TS,
    "MBRF3",
    "BRMBRFACNOR1",
    "MARFRIG GLOBAL FOODS S.A.",
    "Neg. Eletrônica D+1",
    346,
    4918734,
    0.001,
    0.19949999999999998,
    0.2029,
    0.001,
    0.19949999999999998,
    0.2029,
    86864842.44,
    None,
    None,
]  # noqa: E501
_ROW_EVEN = [
    _TS,
    _TS,
    "EVEN3",
    "BREVENACNOR8",
    "EVEN CONSTRUTORA E INCORPORADORA S.A.",
    "Neg. Eletrônica D+1",
    21,
    123504,
    0.0174,
    0.0174,
    0.0174,
    0.0174,
    0.0174,
    0.0174,
    402623.04,
    None,
    None,
]  # noqa: E501
_PAGES = {1: [_ROW_ETF, _ROW_A1AP], 2: [_ROW_MBRF, _ROW_EVEN]}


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


def test_reader_targets_the_btb_loan_balance_endpoint() -> None:
    """The URL names B3's BTBLoanBalance table for the requested session."""
    str_url = BdiBtbLoanBalanceReader(_DATE).build_url(1)

    assert "/BTBLoanBalance/" in str_url
    assert "/2026-12-04/2026-12-04/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The endpoint spans several pages, so the read must run until exhaustion."""
    assert BdiBtbLoanBalanceReader.int_max_pages is None


def test_reader_asks_b3_for_a_row_unique_sort() -> None:
    """Ticker and market identify one row; B3's ticker-only order lets tied rows shift pages."""
    assert BdiBtbLoanBalanceReader.str_sort == "TckrSymb,Market"
    assert BdiBtbLoanBalanceReader(_DATE).build_url(2).endswith("/2/1000?sort=TckrSymb,Market")


@pytest.mark.usefixtures("_patch_download")
def test_read_concatenates_every_page_without_repeating_a_row() -> None:
    """All pages are read and every (ticker, market) pair appears once."""
    df_out = BdiBtbLoanBalanceReader(_DATE).read()

    assert len(df_out) == 4
    assert not df_out.duplicated(["TCKR_SYMB", "MARKET"]).any()


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    df_out = BdiBtbLoanBalanceReader(_DATE).read()

    for str_col in BDI_BTB_LOAN_BALANCE.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    assert str(df_out["QTY_CTRCTS_DAY"].dtype) == "Int64"
    assert str(df_out["VAL_CTRCTS_DAY"].dtype) == "Int64"
    assert df_out["DT_REF"].iloc[0] == _DATE
    assert df_out["RPT_DT"].iloc[0] == _DATE


@pytest.mark.usefixtures("_patch_download")
def test_group_header_columns_are_all_null() -> None:
    """``DNR`` and ``TKR`` are table group headers: present, typed and empty on every row."""
    df_out = BdiBtbLoanBalanceReader(_DATE).read()

    assert df_out["DNR"].isna().all()
    assert df_out["TKR"].isna().all()
    assert str(df_out["DNR"].dtype) == "string"


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiBtbLoanBalanceReader(_DATE).read()
    set_provenance = set(BDI_BTB_LOAN_BALANCE.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiBtbLoanBalanceReader.dict_dtypes)
        | set(BdiBtbLoanBalanceReader.list_date_cols)
        | set(BdiBtbLoanBalanceReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_rates_and_volume_keep_the_source_text_exactly() -> None:
    """Rates and BRL volume equal the source's printed digits — no binary-float noise.

    ``0.19949999999999998`` is how the source prints the rate; it is kept, not rounded, and an
    integer ``BRLValue`` stays an exact ``Decimal`` as well.
    """
    df_out = BdiBtbLoanBalanceReader(_DATE).read()
    df_mbrf = df_out[df_out["TCKR_SYMB"] == "MBRF3"].iloc[0]

    assert df_mbrf["DNR_AVRG_RATE"] == Decimal("0.19949999999999998")
    assert df_mbrf["BRLVALUE"] == Decimal("86864842.44")
    assert df_out["BRLVALUE"].iloc[0] == Decimal(0)
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["BRLVALUE"])
    assert sum(df_out["BRLVALUE"]) == Decimal("87268073.51")


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiBtbLoanBalanceReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_btb_loan_balance").all()
    assert df_out["url"].iloc[0].endswith("/1/1000?sort=TckrSymb,Market")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export no longer exists."""
    assert daily_bulletin.BdiBtbLoanBalanceReader is BdiBtbLoanBalanceReader
    assert "BdiBtbLoanBalanceReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiBtbLoanBalanceReader")
