"""Tests for the tariff-file readers: ``DI`` (BVBG.044.01), ``UN`` (043.01) and ``VA`` (024.01).

Each ``tests/fixtures/*_sample.zip`` is a slice of a genuine file (``DI261207``, ``UN261201``,
``VA261201``) keeping its real shape and header, with records chosen to hit every optional block.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import shutil
import zipfile

import pandas as pd
import pytest

import opendata_b3._internal.utils.http_downloader as http_downloader
from opendata_b3.search_trading_session import (
    FeeDailyUnitCostReader,
    FeeUnitCostReader,
    VariableFeesReader,
)


_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
_CASES = {
    "DI": (FeeDailyUnitCostReader, "fee_daily_unit_cost_DI_sample.zip", date(2026, 12, 7)),
    "UN": (FeeUnitCostReader, "fee_unit_cost_UN_sample.zip", date(2026, 12, 1)),
    "VA": (VariableFeesReader, "variable_fees_VA_sample.zip", date(2026, 12, 1)),
}


def _serve(monkeypatch: pytest.MonkeyPatch, *, path_zip: Path) -> None:
    """Patch the download seam to drop ``path_zip`` where the reader expects the download."""

    def _fake_download(str_url: str, *, path_dest: Path, int_timeout_s: int = 0) -> Path:  # noqa: ARG001
        shutil.copy(path_zip, path_dest)
        return path_dest

    monkeypatch.setattr(http_downloader, "download_file", _fake_download)


def _read(monkeypatch: pytest.MonkeyPatch, *, str_code: str) -> pd.DataFrame:
    cls_reader, str_file, date_ref = _CASES[str_code]
    _serve(monkeypatch, path_zip=_FIXTURES / str_file)
    return cls_reader(date_ref).read()


@pytest.mark.parametrize("str_code", sorted(_CASES))
def test_build_url_is_date_addressed(str_code: str) -> None:
    """The URL carries the file code and the session date as ``{code}{yymmdd}.zip``."""
    cls_reader, _, date_ref = _CASES[str_code]

    assert cls_reader(date_ref).build_url().endswith(f"filelist={str_code}{date_ref:%y%m%d}.zip")


@pytest.mark.parametrize("str_code", sorted(_CASES))
def test_read_stamps_provenance_and_meets_the_contract(
    monkeypatch: pytest.MonkeyPatch, *, str_code: str
) -> None:
    """Every record is a row, the required columns are populated, provenance is stamped."""
    df_out = _read(monkeypatch, str_code=str_code)
    cls_contract = _CASES[str_code][0].cls_contract

    assert len(df_out) == 4 if str_code != "UN" else len(df_out) == 3
    for str_col in cls_contract.tuple_required:
        assert df_out[str_col].notna().all(), str_col
    for str_col in cls_contract.PROVENANCE_COLUMNS:
        assert str_col in df_out.columns
    assert (df_out["source_key"] == cls_contract.str_source_key).all()


def test_daily_unit_cost_values_dates_and_optional_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Amounts are exact ``Decimal`` with ``BRL``; report date is the previous session's."""
    df_out = _read(monkeypatch, str_code="DI")

    assert (df_out["RPT_DT"] == date(2026, 12, 4)).all()
    assert all(isinstance(val, Decimal) for val in df_out["XCHG_FEE_UNIT_COST"])
    assert (df_out["XCHG_FEE_UNIT_COST_CCY"] == "BRL").all()
    assert (df_out["REGN_FEE_UNIT_COST_CCY"] == "BRL").all()
    assert df_out["STRTGY_LEG_CD"].notna().any()
    assert df_out["STRTGY_LEG_CD"].isna().any()
    assert df_out["BACEN_AUCTN_IND"].notna().sum() == 1


def test_unit_cost_reads_the_rollover_block(monkeypatch: pytest.MonkeyPatch) -> None:
    """``UN`` keeps the rollover period and costs, null on records without the block."""
    df_out = _read(monkeypatch, str_code="UN")
    df_rlvr = df_out[df_out["RLVR_INITL_DT"].notna()]

    assert len(df_rlvr) == 1
    assert all(isinstance(val, date) for val in df_rlvr["RLVR_FNL_DT"])
    assert all(isinstance(val, Decimal) for val in df_rlvr["RLVR_XCHG_FEE_UNIT_COST"])
    assert (df_rlvr["RLVR_REGN_FEE_UNIT_COST_CCY"] == "BRL").all()
    assert df_out["RLVR_INITL_DT"].isna().sum() == len(df_out) - 1
    assert (df_out["INITL_APPL_DT"] < df_out["FNL_APPL_DT"]).all()


def test_variable_fees_is_one_wide_row_per_record(monkeypatch: pytest.MonkeyPatch) -> None:
    """A ``FeeInf`` with several optional blocks stays one row; absent blocks are null."""
    df_out = _read(monkeypatch, str_code="VA")

    assert all(isinstance(val, Decimal) for val in df_out["OTHR_FEE_QTN_CONVS_IND_VAL"].dropna())
    assert df_out["OTHR_FEE_QTN_CONVS_IND_VAL"].notna().any()
    assert df_out["PRMC_RDCTN_FCTR"].notna().any()
    assert df_out["PHYS_DLVRY_RATE"].notna().sum() == 1
    assert df_out["STTLM_CTRCT_VAL"].notna().any()
    assert df_out["PRMC_RDCTN_FCTR"].isna().any()
    series_amt = df_out["PRMC_DAILY_FIN_VAL"].notna()
    assert (df_out.loc[series_amt, "PRMC_DAILY_FIN_VAL_CCY"] == "BRL").all()
    assert df_out.loc[~series_amt, "PRMC_DAILY_FIN_VAL_CCY"].isna().all()
    assert (df_out["RPT_DT"] == date(2026, 11, 30)).all()


@pytest.mark.parametrize("str_code", ["UN", "VA"])
def test_an_empty_monthly_archive_is_an_explicit_error(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path, str_code: str
) -> None:
    """Off the monthly calendar B3 serves an empty ZIP; that must not read as an empty frame."""
    path_empty = tmp_path / "empty.zip"
    with zipfile.ZipFile(path_empty, "w"):
        pass
    _serve(monkeypatch, path_zip=path_empty)
    cls_reader, _, date_ref = _CASES[str_code]

    with pytest.raises(ValueError, match=r"(?i)xml"):
        cls_reader(date_ref).read()
