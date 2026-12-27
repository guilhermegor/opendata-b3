"""Readable FPR names: only B3-documented mnemonics get one, the raw name is untouched."""

from __future__ import annotations

from datetime import date
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

from opendata_b3.search_trading_session._primitive_risk_factor_names import (
    LIST_RULES,
    STR_SOURCE_EMAIL,
    STR_SOURCE_EMAIL_READING,
    name_factors,
)
from opendata_b3.search_trading_session.primitive_risk_factors import PrimitiveRiskFactorsReader


def test_name_factors_maps_documented_families_and_leaves_the_rest_unnamed() -> None:
    """Each e-mail family resolves; tickers, ``VL`` volatilities and ``CFXX`` stay ``<NA>``."""
    ser = pd.Series(
        ["PRE", "CIPCA", "CUPOM", "DESAGIOLFT", "GLD", "CFC", "CFB", "FWD_USD", "SB_X",
         "Y_GOV_US", "FCYABC", "PETR4", "VLPETR4", "CIPCA_DAP", "CFXX"],
        index=list(range(100, 115)),
    )  # fmt: skip
    ser_before = ser.copy()
    df_out = name_factors(ser)

    assert ser.equals(ser_before)
    assert df_out.index.tolist() == ser.index.tolist()
    ser_descr = df_out["INFERIDO_FPR_DESCR"]
    assert ser_descr[100] == "Taxa Pre"
    assert ser_descr[101] == "Cupom IPCA"
    assert ser_descr[102] == "Cupom cambial"
    assert ser_descr[103] == "Choque curva LFT"
    assert ser_descr[104] == "Ouro"
    assert ser_descr[107] == "Curva Forward de moeda estrangeira"
    assert ser_descr[109] == "Curva de juros internacional"
    assert ser_descr[105] == ser_descr[106] == "Curva de commodities"
    assert ser_descr[110] == "Convenience yield usada em futuros"
    assert ser_descr[108] == "Choque de debentures"
    assert ser_descr[[111, 112, 113, 114]].isna().all()
    assert set(df_out["INFERIDO_FPR_DESCR_FONTE"].dropna()) == {
        STR_SOURCE_EMAIL,
        STR_SOURCE_EMAIL_READING,
    }
    assert df_out["INFERIDO_FPR_DESCR_FONTE"].isna().tolist() == ser_descr.isna().tolist()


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
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("FatoresPrimitivosRisco.txt", str_text)
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w") as zip_outer:
        zip_outer.writestr("FP261204.zip", buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)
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


def test_rules_are_disjoint_on_sample_mnemonics() -> None:
    """Each sample mnemonic matches exactly one rule, so first-match order cannot matter."""
    for str_mnemonic in [
        "PRE",
        "CIPCA",
        "CUPOM",
        "DESAGIOLFT",
        "GLD",
        "CFC",
        "FWD_USD",
        "SB_X",
        "Y_GOV_US",
        "FCYABC",
    ]:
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
