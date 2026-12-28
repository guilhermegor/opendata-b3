"""Unit tests for ``CurveScenariosReader`` (range responses mocked, no network).

The fixture is a cut of B3's ``CenariosTipoCurva261223.zip`` (session 2026-12-23): factors 2969
and 10334, scenarios 1, 2 and 9999, holding days 0 and 1, the first two vertices, lines unchanged.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from pathlib import Path

from _fakes import answer_range
import pandas as pd
import pytest

from opendata_b3._internal.utils import remote_zip
from opendata_b3.search_trading_session import CurveScenariosReader


_PATH_ZIP = Path(__file__).parents[1] / "fixtures" / "curve_scenarios_sample.zip"


@pytest.fixture
def reader(monkeypatch: pytest.MonkeyPatch) -> CurveScenariosReader:
    """Serve the B3 cut by byte range.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the range seam.

    Returns
    -------
    CurveScenariosReader
        A reader of that session.
    """
    monkeypatch.setattr(
        remote_zip,
        "_get_range",
        partial(answer_range, bytes_zip=_PATH_ZIP.read_bytes(), list_ranges=[]),
    )
    return CurveScenariosReader(date(2026, 12, 23))


@pytest.fixture
def df_day0(reader: CurveScenariosReader) -> pd.DataFrame:
    """Read day 0 of one factor.

    Parameters
    ----------
    reader : CurveScenariosReader
        The reader over the cut.

    Returns
    -------
    pd.DataFrame
        The day-0 rows.
    """
    return reader.read_day0([10334])


def test_build_url_points_at_the_curve_zip() -> None:
    """The URL carries the session date."""
    str_url = CurveScenariosReader(date(2026, 12, 23)).build_url()
    assert str_url.endswith("/RISCO/CenariosTipoCurva261223.zip")


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("DATA", [date(2026, 12, 23)] * 2),
        ("ID_DO_CENARIO", [1, 1]),
        ("DIA_DO_HOLDING_PERIOD", [0, 0]),
        ("DIAS_CORRIDOS_DO_VERTICE", [1, 23]),
        ("DIAS_DE_SAQUE_DO_VERTICE", [1, 15]),
        ("VALOR_EM_PHI1", [Decimal("0.0428"), Decimal("0.0384")]),
        ("VALOR_EM_PHI2", [Decimal("0.0000")] * 2),
    ],
)
def test_read_day0_delivers_the_published_vertices(
    df_day0: pd.DataFrame, *, str_col: str, expected: list
) -> None:
    """Day 0 is the first scenario's vertices, as published."""
    assert df_day0[str_col].tolist() == expected


def test_iter_scenarios_keeps_the_contract_columns(reader: CurveScenariosReader) -> None:
    """The source columns come first, in the layout's order."""
    df_chunk = next(reader.iter_scenarios([2969]))
    assert list(df_chunk.columns[:10]) == [
        "DATA",
        "TIPO",
        "ID_DO_FPR",
        "ID_DO_CENARIO",
        "TIPO_DO_CENARIO",
        "DIA_DO_HOLDING_PERIOD",
        "DIAS_CORRIDOS_DO_VERTICE",
        "DIAS_DE_SAQUE_DO_VERTICE",
        "VALOR_EM_PHI1",
        "VALOR_EM_PHI2",
    ]


def test_iter_scenarios_keeps_a_negative_value_exact(reader: CurveScenariosReader) -> None:
    """A negative curve value stays an exact decimal."""
    df_chunk = next(reader.iter_scenarios([2969], days=[1]))
    assert df_chunk["VALOR_EM_PHI1"].iloc[0] == Decimal("-0.0020")
