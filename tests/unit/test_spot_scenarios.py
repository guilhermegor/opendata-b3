"""Unit tests for ``SpotScenariosReader`` (range responses mocked, no network).

The fixture is a cut of B3's ``CenariosTipoSpot261223.zip`` (session 2026-12-23): the ``SPOT``
member of factor 2923 and the ``PRICE`` member of factor 4904, scenarios 1, 2 and 9999, holding
days 0 and 1, lines unchanged.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from functools import partial
from pathlib import Path

from _fakes import answer_range, zip_bytes
import pandas as pd
import pytest

from opendata_b3._internal.utils import remote_zip
from opendata_b3.search_trading_session import SpotScenariosReader


_PATH_ZIP = Path(__file__).parents[1] / "fixtures" / "spot_scenarios_sample.zip"


def _serve(monkeypatch: pytest.MonkeyPatch, *, bytes_zip: bytes) -> SpotScenariosReader:
    """Serve ``bytes_zip`` by byte range.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the range seam.
    bytes_zip : bytes
        The remote file.

    Returns
    -------
    SpotScenariosReader
        A reader of that session.
    """
    monkeypatch.setattr(
        remote_zip, "_get_range", partial(answer_range, bytes_zip=bytes_zip, list_ranges=[])
    )
    return SpotScenariosReader(date(2026, 12, 23))


@pytest.fixture
def reader(monkeypatch: pytest.MonkeyPatch) -> SpotScenariosReader:
    """Serve the B3 cut.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the range seam.

    Returns
    -------
    SpotScenariosReader
        The reader.
    """
    return _serve(monkeypatch, bytes_zip=_PATH_ZIP.read_bytes())


@pytest.fixture
def df_day0(reader: SpotScenariosReader) -> pd.DataFrame:
    """Read day 0 of every factor.

    Parameters
    ----------
    reader : SpotScenariosReader
        The reader over the cut.

    Returns
    -------
    pd.DataFrame
        The day-0 rows.
    """
    return reader.read()


def test_build_url_points_at_the_spot_zip() -> None:
    """The URL carries the session date."""
    str_url = SpotScenariosReader(date(2026, 12, 23)).build_url()
    assert str_url.endswith("/RISCO/CenariosTipoSpot261223.zip")


@pytest.mark.parametrize(
    ("str_col", "expected"),
    [
        ("ID_DO_FPR", [2923, 4904]),
        ("DIA_DO_HOLDING_PERIOD", [0, 0]),
        ("VALOR_EM_PHI1", [Decimal("166987.0000"), Decimal("5.6200")]),
        ("VALOR_EM_PHI2", [Decimal("0.0000")] * 2),
    ],
)
def test_read_delivers_day0_of_spot_and_price_members(
    df_day0: pd.DataFrame, *, str_col: str, expected: list
) -> None:
    """One day-0 row per factor, from both member families."""
    assert df_day0[str_col].tolist() == expected


def test_iter_scenarios_reads_a_price_member(reader: SpotScenariosReader) -> None:
    """A ``PRICE`` member is streamed like a ``SPOT`` one."""
    df_chunk = next(reader.iter_scenarios([4904]))
    assert set(df_chunk["member"]) == {"SCENARIO_PRICE_P0000_FPR_4904.txt"}


def test_iter_scenarios_keeps_the_contract_columns(reader: SpotScenariosReader) -> None:
    """The source columns come first, in the layout's order."""
    df_chunk = next(reader.iter_scenarios([2923]))
    assert list(df_chunk.columns[:8]) == [
        "DATA",
        "TIPO",
        "ID_DO_FPR",
        "ID_DO_CENARIO",
        "TIPO_DO_CENARIO",
        "DIA_DO_HOLDING_PERIOD",
        "VALOR_EM_PHI1",
        "VALOR_EM_PHI2",
    ]


def test_two_members_of_one_factor_are_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    """A factor in both families would lose one of its members, so it raises."""
    bytes_zip = zip_bytes(
        {f"SCENARIO_{str_family}_P0000_FPR_1.txt": "x" for str_family in ("SPOT", "PRICE")}
    )
    with pytest.raises(ValueError, match="two members"):
        _serve(monkeypatch, bytes_zip=bytes_zip).read_day0([1])
