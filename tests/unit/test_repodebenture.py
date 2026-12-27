"""Unit tests for the BDI debenture repurchase trades reader (``Repodebenture``).

The lifecycle itself is covered by ``test_base_bdi_reader``; here the reader's **declarations**
are checked — endpoint, contract, dtypes, pagination mode — offline, against rows excerpted from
a live response (session 2026-12-04). The excerpt keeps the source's irregularities: one
instrument trades twice for the same commitment date (``BATA11``), and ``FinancialValue`` mixes
integers (``19528886``) with decimals (``27990523.6``).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

import opendata_b3
from opendata_b3 import daily_bulletin
from opendata_b3._internal.config.contracts import BDI_REPODEBENTURE
from opendata_b3.daily_bulletin import BdiRepodebentureReader


_DATE = date(2026, 12, 4)
_TS = "2026-12-04T00:00:00"
_COLUMNS = [
    "RptDt",
    "TckrSymb",
    "NumberOfDealings",
    "QuantityTraded",
    "CommitmentDate",
    "Term",
    "FinancialValue",
]
_ROW_BATA_1 = [_TS, "BATA11", 1, 6840, "2026-12-07T00:00:00", 3, 7597977.45]
_ROW_BATA_2 = [_TS, "BATA11", 1, 25184, "2026-12-07T00:00:00", 3, 27990523.6]
_ROW_FLVY_INT = [_TS, "FLVY11", 4, 16867, "2027-01-18T00:00:00", 45, 19528886]
_ROW_FLVY_DEC = [_TS, "FLVY11", 1, 678, "2026-12-07T00:00:00", 3, 784999.39]
_ROW_PCHSE4 = [_TS, "PCHSE4", 1, 221545563, "2026-12-07T00:00:00", 3, 720874922.44]
_PAGES = {1: [_ROW_BATA_1, _ROW_BATA_2, _ROW_FLVY_INT], 2: [_ROW_FLVY_DEC, _ROW_PCHSE4]}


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


def test_reader_targets_the_repodebenture_endpoint() -> None:
    """The URL names B3's Repodebenture table for the requested session."""
    str_url = BdiRepodebentureReader(_DATE).build_url(1)

    assert "/Repodebenture/" in str_url
    assert "/2026-12-04/2026-12-04/" in str_url


def test_reader_is_declared_paginated() -> None:
    """The endpoint spans several pages, so the read must run until exhaustion."""
    assert BdiRepodebentureReader.int_max_pages is None


def test_reader_sorts_by_every_column_but_the_report_date() -> None:
    """Rows are distinct, so sorting on all other columns leaves no tie to shift pages."""
    list_sort = BdiRepodebentureReader.str_sort.split(",")
    list_fields = [str_col for str_col in _COLUMNS if str_col != "RptDt"]

    assert sorted(list_sort) == sorted(list_fields)
    assert (
        BdiRepodebentureReader(_DATE)
        .build_url(2)
        .endswith(f"/2/1000?sort={BdiRepodebentureReader.str_sort}")
    )


@pytest.mark.usefixtures("_patch_download")
def test_read_concatenates_every_page_without_repeating_a_row() -> None:
    """All pages are read; an instrument with two trades on one date keeps both rows."""
    df_out = BdiRepodebentureReader(_DATE).read()

    assert len(df_out) == 5
    assert not df_out.duplicated(list(BDI_REPODEBENTURE.tuple_required)).any()
    assert (df_out["TCKR_SYMB"] == "BATA11").sum() == 2


@pytest.mark.usefixtures("_patch_download")
def test_read_returns_the_contract_columns_typed() -> None:
    """The frame carries the contract's columns, typed as declared, plus provenance."""
    df_out = BdiRepodebentureReader(_DATE).read()

    for str_col in BDI_REPODEBENTURE.output_columns:
        assert str_col in df_out.columns
    assert str(df_out["TCKR_SYMB"].dtype) == "string"
    for str_col in ("NUMBER_OF_DEALINGS", "QUANTITY_TRADED", "TERM"):
        assert str(df_out[str_col].dtype) == "Int64"
    assert df_out["RPT_DT"].iloc[0] == _DATE
    assert df_out["COMMITMENT_DATE"].iloc[0] == date(2026, 12, 7)
    assert df_out["COMMITMENT_DATE"].iloc[2] == date(2027, 1, 18)


@pytest.mark.usefixtures("_patch_download")
def test_no_column_is_null() -> None:
    """The source populates all seven columns on every row."""
    df_out = BdiRepodebentureReader(_DATE).read()

    assert not df_out[list(BDI_REPODEBENTURE.tuple_required)].isna().any().any()


@pytest.mark.usefixtures("_patch_download")
def test_every_source_column_is_explicitly_typed() -> None:
    """No column reaches the frame with a pandas-inferred dtype."""
    df_out = BdiRepodebentureReader(_DATE).read()
    set_provenance = set(BDI_REPODEBENTURE.PROVENANCE_COLUMNS)
    set_source_cols = {str_col for str_col in df_out.columns if str_col not in set_provenance}
    set_declared = (
        set(BdiRepodebentureReader.dict_dtypes)
        | set(BdiRepodebentureReader.list_date_cols)
        | set(BdiRepodebentureReader.list_decimal_cols)
    )

    assert set_source_cols == set_declared


@pytest.mark.usefixtures("_patch_download")
def test_financial_value_keeps_the_source_text_exactly() -> None:
    """The BRL value equals the source's printed digits; an integer stays an exact Decimal."""
    df_out = BdiRepodebentureReader(_DATE).read()

    assert df_out["FINANCIAL_VALUE"].iloc[1] == Decimal("27990523.6")
    assert df_out["FINANCIAL_VALUE"].iloc[2] == Decimal(19528886)
    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["FINANCIAL_VALUE"])
    assert sum(df_out["FINANCIAL_VALUE"]) == Decimal("776777308.88")


@pytest.mark.usefixtures("_patch_download")
def test_read_stamps_this_readers_source_key() -> None:
    """Provenance carries this dataset's key, so bronze rows are attributable."""
    df_out = BdiRepodebentureReader(_DATE).read()

    assert (df_out["source_key"] == "bdi_repodebenture").all()
    assert df_out["url"].iloc[0].endswith(f"/1/1000?sort={BdiRepodebentureReader.str_sort}")


def test_reader_is_exported_from_its_section_and_not_from_the_root() -> None:
    """A consumer imports from the macro-section; the flat root export no longer exists."""
    assert daily_bulletin.BdiRepodebentureReader is BdiRepodebentureReader
    assert "BdiRepodebentureReader" in daily_bulletin.__all__
    assert not hasattr(opendata_b3, "BdiRepodebentureReader")
