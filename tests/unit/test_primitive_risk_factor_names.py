"""Readable FPR names: only B3-documented mnemonics get one, the raw name is untouched."""

from __future__ import annotations

from datetime import date

from _fakes import zip_bytes
import pandas as pd
import pytest
from served_downloads import serve

from opendata_b3.search_trading_session._primitive_risk_factor_names import (
    LIST_RULES,
    STR_SOURCE_EMAIL,
    STR_SOURCE_EMAIL_READING,
    name_factors,
)
from opendata_b3.search_trading_session.primitive_risk_factors import PrimitiveRiskFactorsReader


_FACTORS = [
    "PRE",
    "CIPCA",
    "CUPOM",
    "DESAGIOLFT",
    "GLD",
    "CFC",
    "CFB",
    "FWD_USD",
    "SB_X",
    "Y_GOV_US",
    "FCYABC",
    "PETR4",
    "VLPETR4",
    "CIPCA_DAP",
    "CFXX",
]


@pytest.fixture
def ser_factors() -> pd.Series:
    """Build one mnemonic per e-mail family and some without one.

    Returns
    -------
    pd.Series
        Mnemonics, indexed from 100.
    """
    return pd.Series(_FACTORS, index=list(range(100, 115)))


def test_name_factors_does_not_change_its_input(ser_factors: pd.Series) -> None:
    """The input series is untouched."""
    ser_before = ser_factors.copy()
    name_factors(ser_factors)

    assert ser_factors.equals(ser_before)


def test_name_factors_keeps_the_index(ser_factors: pd.Series) -> None:
    """The answer is aligned on the input."""
    assert name_factors(ser_factors).index.tolist() == ser_factors.index.tolist()


@pytest.mark.parametrize(
    ("int_label", "str_descr"),
    [
        (100, "Taxa Pre"),
        (101, "Cupom IPCA"),
        (102, "Cupom cambial"),
        (103, "Choque curva LFT"),
        (104, "Ouro"),
        (107, "Curva Forward de moeda estrangeira"),
        (109, "Curva de juros internacional"),
        (105, "Curva de commodities"),
        (106, "Curva de commodities"),
        (110, "Convenience yield usada em futuros"),
        (108, "Choque de debentures"),
    ],
)
def test_name_factors_maps_documented_families(
    ser_factors: pd.Series, *, int_label: int, str_descr: str
) -> None:
    """Each e-mail family resolves."""
    assert name_factors(ser_factors)["INFERIDO_FPR_DESCR"][int_label] == str_descr


def test_name_factors_leaves_the_rest_unnamed(ser_factors: pd.Series) -> None:
    """Tickers, ``VL`` volatilities and ``CFXX`` stay ``<NA>``."""
    ser_descr = name_factors(ser_factors)["INFERIDO_FPR_DESCR"]

    assert ser_descr[[111, 112, 113, 114]].isna().all()


def test_name_factors_states_both_sources(ser_factors: pd.Series) -> None:
    """A name comes from the e-mail or from a reading of it."""
    ser_source = name_factors(ser_factors)["INFERIDO_FPR_DESCR_FONTE"].dropna()

    assert set(ser_source) == {STR_SOURCE_EMAIL, STR_SOURCE_EMAIL_READING}


def test_name_factors_states_a_source_only_for_a_name(ser_factors: pd.Series) -> None:
    """Source and name are null together."""
    df_out = name_factors(ser_factors)
    list_source_null = df_out["INFERIDO_FPR_DESCR_FONTE"].isna().tolist()

    assert list_source_null == df_out["INFERIDO_FPR_DESCR"].isna().tolist()


@pytest.fixture
def df_out_read_appends_names_and_keeps_raw(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    The enrichment adds columns without dropping rows or rewriting ``NOME_DO_FPR``.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    str_text = (
        "01;04/12/2026\n"
        "02;1422;VLRAPT4;2;1;BVMF;200000008810;8;0;0;0\n"
        "02;2941;CFC;1;1;BVMF;10008788;8;360;252;2\n"
    )
    bytes_inner = zip_bytes({"FatoresPrimitivosRisco.txt": str_text})
    bytes_outer = zip_bytes({"FP261204.zip": bytes_inner})
    serve(monkeypatch, fn_body=lambda _url: bytes_outer)
    return PrimitiveRiskFactorsReader(date(2026, 12, 4)).read()


def test_read_appends_names_and_keeps_raw_fpr_nm_with_the_nome_do_fpr_values(
    df_out_read_appends_names_and_keeps_raw: pd.DataFrame,
) -> None:
    """Read appends names and keeps raw fpr nm with the nome do fpr values."""
    df_out = df_out_read_appends_names_and_keeps_raw

    assert df_out["NOME_DO_FPR"].tolist() == ["VLRAPT4", "CFC"]


def test_read_appends_names_and_keeps_raw_fpr_nm_with_the_inferido_fpr_descr_values(
    df_out_read_appends_names_and_keeps_raw: pd.DataFrame,
) -> None:
    """Read appends names and keeps raw fpr nm with the inferido fpr descr values."""
    df_out = df_out_read_appends_names_and_keeps_raw

    assert df_out["INFERIDO_FPR_DESCR"].isna().tolist() == [True, False]


def test_read_appends_names_and_keeps_raw_with_inferido_fpr_descr_of_the_second_row(
    df_out_read_appends_names_and_keeps_raw: pd.DataFrame,
) -> None:
    """Read appends names and keeps raw with inferido fpr descr of the second row."""
    df_out = df_out_read_appends_names_and_keeps_raw

    assert df_out["INFERIDO_FPR_DESCR"].iloc[1] == "Curva de commodities"


@pytest.mark.parametrize(
    "str_mnemonic",
    ["PRE", "CIPCA", "CUPOM", "DESAGIOLFT", "GLD", "CFC", "FWD_USD", "SB_X", "Y_GOV_US", "FCYABC"],
)
def test_rules_are_disjoint_on_sample_mnemonics(str_mnemonic: str) -> None:
    """Each sample mnemonic matches exactly one rule, so first-match order cannot matter."""
    assert sum(bool(cls.fullmatch(str_mnemonic)) for cls, *_ in LIST_RULES) == 1


@pytest.fixture
def df_out() -> pd.DataFrame:
    """Arrange the case below.

    A CF-letter row carries the "own reading" source, other rows the plain e-mail one.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return name_factors(pd.Series(["CFC", "GLD", "CFHF11"]))


def test_name_factors_flags_the_cf_reading_with_the_inferido_fpr_descr_fonte_values(
    df_out: pd.DataFrame,
) -> None:
    """Name factors flags the cf reading with the inferido fpr descr fonte values."""
    assert df_out["INFERIDO_FPR_DESCR_FONTE"].tolist()[:2] == [
        STR_SOURCE_EMAIL_READING,
        STR_SOURCE_EMAIL,
    ]


def test_name_factors_flags_the_cf_with_missing_inferido_fpr_descr_fonte_of_the(
    df_out: pd.DataFrame,
) -> None:
    """Name factors flags the cf with missing inferido fpr descr fonte of the."""
    assert pd.isna(df_out["INFERIDO_FPR_DESCR_FONTE"].iloc[2])
