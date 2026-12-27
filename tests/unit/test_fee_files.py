"""Tests for the tariff-file readers: ``DI`` (BVBG.044.01), ``UN`` (043.01) and ``VA`` (024.01).

Each ``tests/fixtures/*_sample.zip`` is a slice of a genuine file (``DI261207``, ``UN261201``,
``VA261201``) keeping its real shape and header, with records chosen to hit every optional block.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import zipfile

import pandas as pd
import pytest
from served_downloads import serve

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
    serve(monkeypatch, fn_body=lambda _url: path_zip.read_bytes())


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
def test_read_keeps_every_record(monkeypatch: pytest.MonkeyPatch, *, str_code: str) -> None:
    """Every record is a row."""
    assert len(_read(monkeypatch, str_code=str_code)) == (3 if str_code == "UN" else 4)


@pytest.mark.parametrize("str_code", sorted(_CASES))
def test_read_populates_the_required_columns(
    monkeypatch: pytest.MonkeyPatch, *, str_code: str
) -> None:
    """The columns the contract requires are never null."""
    list_required = list(_CASES[str_code][0].cls_contract.tuple_required)

    assert _read(monkeypatch, str_code=str_code)[list_required].notna().all().all()


@pytest.mark.parametrize("str_code", sorted(_CASES))
def test_read_stamps_the_provenance_columns(
    monkeypatch: pytest.MonkeyPatch, *, str_code: str
) -> None:
    """Provenance is stamped."""
    set_provenance = set(_CASES[str_code][0].cls_contract.PROVENANCE_COLUMNS)

    assert set_provenance <= set(_read(monkeypatch, str_code=str_code).columns)


@pytest.mark.parametrize("str_code", sorted(_CASES))
def test_read_stamps_the_source_key(monkeypatch: pytest.MonkeyPatch, *, str_code: str) -> None:
    """Each row carries the reader's source key."""
    df_out = _read(monkeypatch, str_code=str_code)

    assert (df_out["source_key"] == _CASES[str_code][0].cls_contract.str_source_key).all()


@pytest.fixture
def df_out_daily_unit_cost_values_dates_and(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Amounts are exact ``Decimal`` with ``BRL``; report date is the previous session's.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return _read(monkeypatch, str_code="DI")


def test_daily_unit_cost_values_dates_and_optional_columns_every_rpt_dt_is_2026_12_04(
    df_out_daily_unit_cost_values_dates_and: pd.DataFrame,
) -> None:
    """Daily unit cost values dates and optional columns every rpt dt is 2026 12 04."""
    df_out = df_out_daily_unit_cost_values_dates_and
    assert (df_out["RPT_DT"] == date(2026, 12, 4)).all()


def test_daily_unit_cost_values_dates_and_xchg_fee_unit_cost_holds_only_decimals(
    df_out_daily_unit_cost_values_dates_and: pd.DataFrame,
) -> None:
    """Daily unit cost values dates and xchg fee unit cost holds only decimals."""
    df_out = df_out_daily_unit_cost_values_dates_and
    assert all(isinstance(val, Decimal) for val in df_out["XCHG_FEE_UNIT_COST"])


@pytest.mark.parametrize("str_col", ["XCHG_FEE_UNIT_COST_CCY", "REGN_FEE_UNIT_COST_CCY"])
def test_daily_unit_cost_values_dates_and_optional_columns_holds_in_every_row(
    df_out_daily_unit_cost_values_dates_and: pd.DataFrame, *, str_col: str
) -> None:
    """Daily unit cost values dates and optional columns holds in every row."""
    df_out = df_out_daily_unit_cost_values_dates_and
    assert (df_out[str_col] == "BRL").all()


def test_daily_unit_cost_values_dates_and_optional_columns_strtgy_leg_cd_has_a_value(
    df_out_daily_unit_cost_values_dates_and: pd.DataFrame,
) -> None:
    """Daily unit cost values dates and optional columns strtgy leg cd has a value."""
    df_out = df_out_daily_unit_cost_values_dates_and
    assert df_out["STRTGY_LEG_CD"].notna().any()


def test_some_records_have_no_strategy_leg_code(
    df_out_daily_unit_cost_values_dates_and: pd.DataFrame,
) -> None:
    """Some records have no strategy leg code."""
    df_out = df_out_daily_unit_cost_values_dates_and

    assert df_out["STRTGY_LEG_CD"].isna().any()


def test_only_one_row_has_the_central_bank_auction_flag(
    df_out_daily_unit_cost_values_dates_and: pd.DataFrame,
) -> None:
    """Only one row has the central bank auction flag."""
    df_out = df_out_daily_unit_cost_values_dates_and
    assert df_out["BACEN_AUCTN_IND"].notna().sum() == 1


@pytest.fixture
def arranged_unit_cost_reads_the_rollover_block(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    ``UN`` keeps the rollover period and costs, null on records without the block.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_out, df_rlvr, as arranged.
    """
    df_out = _read(monkeypatch, str_code="UN")
    df_rlvr = df_out[df_out["RLVR_INITL_DT"].notna()]
    return df_out, df_rlvr


def test_unit_cost_reads_the_rollover_block_rlvr_has_1_row(
    arranged_unit_cost_reads_the_rollover_block: tuple,
) -> None:
    """Unit cost reads the rollover block rlvr has 1 row."""
    _, df_rlvr = arranged_unit_cost_reads_the_rollover_block
    assert len(df_rlvr) == 1


def test_unit_cost_reads_the_rollover_block_rlvr_fnl_dt_holds_only_dates(
    arranged_unit_cost_reads_the_rollover_block: tuple,
) -> None:
    """Unit cost reads the rollover block rlvr fnl dt holds only dates."""
    _, df_rlvr = arranged_unit_cost_reads_the_rollover_block
    assert all(isinstance(val, date) for val in df_rlvr["RLVR_FNL_DT"])


def test_unit_cost_reads_the_rollover_rlvr_xchg_fee_unit_cost_holds_only_decimals(
    arranged_unit_cost_reads_the_rollover_block: tuple,
) -> None:
    """Unit cost reads the rollover rlvr xchg fee unit cost holds only decimals."""
    _, df_rlvr = arranged_unit_cost_reads_the_rollover_block
    assert all(isinstance(val, Decimal) for val in df_rlvr["RLVR_XCHG_FEE_UNIT_COST"])


def test_unit_cost_reads_the_rollover_block_every_rlvr_regn_fee_unit_cost_ccy_is_brl(
    arranged_unit_cost_reads_the_rollover_block: tuple,
) -> None:
    """Unit cost reads the rollover block every rlvr regn fee unit cost ccy is brl."""
    _, df_rlvr = arranged_unit_cost_reads_the_rollover_block
    assert (df_rlvr["RLVR_REGN_FEE_UNIT_COST_CCY"] == "BRL").all()


def test_only_one_row_has_a_rollover_start_date(
    arranged_unit_cost_reads_the_rollover_block: tuple,
) -> None:
    """Only one row has a rollover start date."""
    df_out, _ = arranged_unit_cost_reads_the_rollover_block
    assert df_out["RLVR_INITL_DT"].isna().sum() == len(df_out) - 1


def test_every_application_period_starts_before_it_ends(
    arranged_unit_cost_reads_the_rollover_block: tuple,
) -> None:
    """Every application period starts before it ends."""
    df_out, _ = arranged_unit_cost_reads_the_rollover_block
    assert (df_out["INITL_APPL_DT"] < df_out["FNL_APPL_DT"]).all()


@pytest.fixture
def df_variable_fees(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Read the variable fees file.

    A ``FeeInf`` with several optional blocks stays one row; absent blocks are null.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    pd.DataFrame
        The frame.
    """
    return _read(monkeypatch, str_code="VA")


def test_variable_fee_quantities_are_decimals(df_variable_fees: pd.DataFrame) -> None:
    """The conversion indicator values are ``Decimal``."""
    series_values = df_variable_fees["OTHR_FEE_QTN_CONVS_IND_VAL"].dropna()

    assert all(isinstance(val, Decimal) for val in series_values)


@pytest.mark.parametrize(
    "str_col", ["OTHR_FEE_QTN_CONVS_IND_VAL", "PRMC_RDCTN_FCTR", "STTLM_CTRCT_VAL"]
)
def test_variable_fee_optional_blocks_are_read(
    df_variable_fees: pd.DataFrame, *, str_col: str
) -> None:
    """Each optional block fills its column in some record."""
    assert df_variable_fees[str_col].notna().any()


def test_variable_fee_has_one_physical_delivery_rate(df_variable_fees: pd.DataFrame) -> None:
    """One record sends the physical delivery rate."""
    assert df_variable_fees["PHYS_DLVRY_RATE"].notna().sum() == 1


def test_variable_fee_absent_blocks_are_null(df_variable_fees: pd.DataFrame) -> None:
    """A record without the reduction factor keeps it null."""
    assert df_variable_fees["PRMC_RDCTN_FCTR"].isna().any()


def test_variable_fee_daily_amounts_are_in_reais(df_variable_fees: pd.DataFrame) -> None:
    """Every daily financial value carries ``BRL``."""
    series_amt = df_variable_fees["PRMC_DAILY_FIN_VAL"].notna()

    assert (df_variable_fees.loc[series_amt, "PRMC_DAILY_FIN_VAL_CCY"] == "BRL").all()


def test_variable_fee_without_daily_amount_has_no_currency(
    df_variable_fees: pd.DataFrame,
) -> None:
    """No amount, no currency."""
    series_amt = df_variable_fees["PRMC_DAILY_FIN_VAL"].notna()

    assert df_variable_fees.loc[~series_amt, "PRMC_DAILY_FIN_VAL_CCY"].isna().all()


def test_variable_fee_report_date_is_the_previous_session(
    df_variable_fees: pd.DataFrame,
) -> None:
    """The report date is the previous session's."""
    assert (df_variable_fees["RPT_DT"] == date(2026, 11, 30)).all()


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
