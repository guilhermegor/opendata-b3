"""Unit tests for the variable-income trade-by-trade reader.

The fixture is the header and two whole lines of ``type=2`` of 2026-12-22, bytes untouched; the
server sends such a text file inside a ZIP, so the test zips it. The checks shared with the
derivatives reader are tested there.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from _downloads import recording, serve_downloads, zip_bytes
import pytest

from opendata_b3.daily_bulletin import BdiTickByTickVariableIncomeReader


_FIXTURES = Path(__file__).parents[1] / "fixtures" / "bdi_tick_by_tick_variable_income"


@pytest.fixture
def tuple_read_type_2(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Read the type 2 file.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    tuple
        The frame and the URLs asked for.
    """
    list_urls: list[str] = []
    str_text = (_FIXTURES / "trades_2026-12-22.txt").read_bytes()
    bytes_zip = zip_bytes({"trades.txt": str_text})
    serve_downloads(monkeypatch, fn_answer=recording(list_urls, fn_answer=lambda _url: bytes_zip))
    return BdiTickByTickVariableIncomeReader(date(2026, 12, 22)).read(), list_urls


def test_the_reader_asks_for_the_type_2_file(tuple_read_type_2: tuple) -> None:
    """The reader asks for ``type=2``."""
    assert tuple_read_type_2[1] == [
        "https://drp.b3.com.br/rapinegocios/tickercsv/2026-12-22?type=2"
    ]


@pytest.mark.parametrize(
    ("str_col", "list_expected"),
    [
        ("CODIGO_INSTRUMENTO", ["BAER39", "LFTB11"]),
        ("PRECO_NEGOCIO", [Decimal("21.080"), Decimal("130.950")]),
        ("TIPO_SESSAO_PREGAO", ["1", "6"]),
    ],
)
def test_reads_the_type_2_file(
    tuple_read_type_2: tuple, *, str_col: str, list_expected: list
) -> None:
    """The rows are typed."""
    assert tuple_read_type_2[0][str_col].tolist() == list_expected


def test_the_type_2_file_is_stamped_with_its_source_key(tuple_read_type_2: tuple) -> None:
    """Provenance carries this dataset's key."""
    assert tuple_read_type_2[0]["source_key"].iloc[0] == "bdi_tick_by_tick_variable_income"
