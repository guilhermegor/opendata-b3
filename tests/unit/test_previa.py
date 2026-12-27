"""Unit tests for the BDI preview of the index portfolios.

The tables are verbatim excerpts of live ``Previa`` responses, keeping only the keys the reader
reads: session 2026-12-22 (``UTIL`` whole, two rows of ``IBRX``, ``IMOB`` as it came, empty) and
session 2026-12-01 (two rows of ``IBRX``, ``ITAG`` empty). Each row is one position wider than
its header.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.previa import BDI_PREVIA
from opendata_b3.daily_bulletin import BdiPreviaReader


_DATE = date(2026, 12, 22)
_SECOND = "2ª Prévia dos Índices"
_TABLE_1222 = {
    "friendlyName": "Prévia das Carteiras Teóricas de Índices",
    "children": [
        {
            "friendlyName": "1ª Prévia dos Índices",
            "children": [
                {
                    "friendlyName": "IBRX",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "IMOB",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "UTIL",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
            ],
        },
        {
            "friendlyName": "2ª Prévia dos Índices",
            "children": [
                {
                    "friendlyName": "IBRX",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [
                        ["ABEV3", "AMBEV S/A", "ON", 4043349180, 2.579, None],
                        [
                            "ALOS3",
                            "ALLOS",  # codespell:ignore
                            "ON      NM",
                            478996958,
                            0.5243,
                            None,
                        ],
                    ],
                },
                {
                    "friendlyName": "IMOB",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "UTIL",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [
                        ["ALUP11", "ALUPAR", "UNT     N2", 157537587, 1.1857, None],
                        ["AURE3", "AUREN", "ON      NM", 317886569, 0.8564, None],
                        ["AXIA3", "AXIA ENERGIA", "ON      NM", 1761504236, 18.995, None],
                        ["AXIA7", "AXIA ENERGIA", "PNC     N1", 91822416, 1.0049, None],
                        ["CMIG4", "CEMIG", "PN      N1", 1823593065, 4.5739, None],
                        ["CPFE3", "CPFL ENERGIA", "ON      NM", 187732538, 1.7881, None],
                        ["CPLE3", "COPEL", "ON      NM", 2969660590, 10.0615, None],
                        ["CSMG3", "COPASA", "ON      NM", 379172627, 5.4603, None],
                        ["EGIE3", "ENGIE BRASIL", "ON      NM", 443076690, 2.5492, None],
                        ["ENEV3", "ENEVA", "ON      NM", 1916896275, 11.8242, None],
                        ["ENGI11", "ENERGISA", "UNT     N2", 358085210, 4.0116, None],
                        ["EQTL3", "EQUATORIAL", "ON  ATZ NM", 1246008097, 9.8249, None],
                        ["ISAE4", "ISA ENERGIA", "PN      N1", 460013216, 2.6831, None],
                        ["ORVR3", "ORIZON", "ON      NM", 220550864, 0.8957, None],
                        ["SAPR11", "SANEPAR", "UNT     N2", 201077478, 1.5467, None],
                        ["SBSP3", "SABESP", "ON      NM", 3179195248, 19.9999, None],
                        ["TAEE11", "TAESA", "UNT     N2", 218568234, 1.9142, None],
                    ],
                },
            ],
        },
        {
            "friendlyName": "3ª Prévia dos Índices",
            "children": [
                {
                    "friendlyName": "IBRX",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "IMOB",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "UTIL",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
            ],
        },
    ],
}
_TABLE_1201 = {
    "friendlyName": "Prévia das Carteiras Teóricas de Índices",
    "children": [
        {
            "friendlyName": "1ª Prévia dos Índices",
            "children": [
                {
                    "friendlyName": "IBRX",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [
                        ["ABEV3", "AMBEV S/A", "ON", 4043349180, 2.4876, None],
                        [
                            "ALOS3",
                            "ALLOS",  # codespell:ignore
                            "ON      NM",
                            478996958,
                            0.5227,
                            None,
                        ],
                    ],
                },
                {
                    "friendlyName": "ITAG",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
            ],
        },
        {
            "friendlyName": "2ª Prévia dos Índices",
            "children": [
                {
                    "friendlyName": "IBRX",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "ITAG",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
            ],
        },
        {
            "friendlyName": "3ª Prévia dos Índices",
            "children": [
                {
                    "friendlyName": "IBRX",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "ITAG",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "Stock"},
                        {"name": "CodeType"},
                        {"name": "QtyTheoretical"},
                        {"name": "StockParticipation"},
                    ],
                    "values": [],
                },
            ],
        },
    ],
}


def _serve(monkeypatch: pytest.MonkeyPatch, *, dict_table: dict) -> None:
    """Serve ``dict_table`` as the single page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    dict_table : dict
        The payload's ``table`` object.
    """

    def _fake_download(
        str_url: str,
        *,
        path_dest: Path,
        int_timeout_s: int = 30,
        bytes_payload: bytes | None = None,
        str_content_type: str | None = None,
    ) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_bytes(json.dumps({"table": dict_table}).encode("utf-8"))
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


@pytest.fixture
def str_url_reader_targets_a_single_page_and() -> str:
    """Arrange this case: one page of ``Previa``, with one column per level of children.

    Returns
    -------
    str
        str_url, as arranged.
    """
    return BdiPreviaReader(_DATE).build_url(1)


def test_reader_targets_a_single_page_and_two_ending_in_previa_2026_12_22_2026(
    str_url_reader_targets_a_single_page_and: str,
) -> None:
    """Reader targets a single page and two ending in previa 2026 12 22 2026."""
    str_url = str_url_reader_targets_a_single_page_and

    assert str_url.endswith("/Previa/2026-12-22/2026-12-22/1/1000")


@pytest.mark.usefixtures("str_url_reader_targets_a_single_page_and")
def test_reader_targets_a_single_page_and_two_levels_with_max_pages() -> None:
    """Reader targets a single page and two levels with max pages."""
    assert BdiPreviaReader.int_max_pages == 1


@pytest.mark.usefixtures("str_url_reader_targets_a_single_page_and")
def test_reader_targets_a_single_page_and_two_levels_with_child_cols() -> None:
    """Reader targets a single page and two levels with child cols."""
    assert BdiPreviaReader.tuple_child_cols == ("PREVIEW", "INDEX_CODE")


@pytest.fixture
def df_out_read_stacks_the_filled_preview_typed(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange the case below.

    Only the second preview had rows, and ``IMOB`` came empty in it; no date column.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, dict_table=_TABLE_1222)
    return BdiPreviaReader(_DATE).read()


def test_read_stacks_the_filled_preview_typed_with_the_columns_in_order(
    df_out_read_stacks_the_filled_preview_typed: pd.DataFrame,
) -> None:
    """Read stacks the filled preview typed with the columns in order."""
    df_out = df_out_read_stacks_the_filled_preview_typed

    assert list(df_out.columns) == list(BDI_PREVIA.tuple_required) + list(
        BDI_PREVIA.PROVENANCE_COLUMNS
    )


def test_read_stacks_the_filled_preview_typed_with_the_preview_values(
    df_out_read_stacks_the_filled_preview_typed: pd.DataFrame,
) -> None:
    """Read stacks the filled preview typed with the preview values."""
    df_out = df_out_read_stacks_the_filled_preview_typed

    assert df_out["PREVIEW"].unique().tolist() == [_SECOND]


def test_read_stacks_the_filled_preview_typed_with_the_index_code_values(
    df_out_read_stacks_the_filled_preview_typed: pd.DataFrame,
) -> None:
    """Read stacks the filled preview typed with the index code values."""
    df_out = df_out_read_stacks_the_filled_preview_typed

    assert df_out["INDEX_CODE"].unique().tolist() == ["IBRX", "UTIL"]


def test_read_stacks_the_filled_preview_typed_typing_qty_theoretical(
    df_out_read_stacks_the_filled_preview_typed: pd.DataFrame,
) -> None:
    """Read stacks the filled preview typed typing qty theoretical."""
    df_out = df_out_read_stacks_the_filled_preview_typed

    assert df_out["QTY_THEORETICAL"].dtype.name == "Int64"


def test_read_stacks_the_filled_preview_with_decimal_values_in_stock_participation(
    df_out_read_stacks_the_filled_preview_typed: pd.DataFrame,
) -> None:
    """Read stacks the filled preview with decimal values in stock participation."""
    df_out = df_out_read_stacks_the_filled_preview_typed

    assert all(isinstance(cls_v, Decimal) for cls_v in df_out["STOCK_PARTICIPATION"])


@pytest.fixture
def df_out_the_first_preview_had_itag_empty(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: which index comes empty changes between previews.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, dict_table=_TABLE_1201)
    return BdiPreviaReader(date(2026, 12, 1)).read()


def test_the_first_preview_had_itag_empty_with_the_preview_values(
    df_out_the_first_preview_had_itag_empty: pd.DataFrame,
) -> None:
    """The first preview had itag empty with the preview values."""
    df_out = df_out_the_first_preview_had_itag_empty

    assert df_out["PREVIEW"].unique().tolist() == ["1ª Prévia dos Índices"]


def test_the_first_preview_had_itag_empty_with_the_index_code_values(
    df_out_the_first_preview_had_itag_empty: pd.DataFrame,
) -> None:
    """The first preview had itag empty with the index code values."""
    df_out = df_out_the_first_preview_had_itag_empty

    assert df_out["INDEX_CODE"].unique().tolist() == ["IBRX"]


def test_a_portfolio_that_does_not_sum_to_100_is_published_as_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``UTIL`` of 2026-12-22 sums to 99.1753."""
    _serve(monkeypatch, dict_table=_TABLE_1222)

    df_out = BdiPreviaReader(_DATE).read()

    series_util = df_out.loc[df_out["INDEX_CODE"] == "UTIL", "STOCK_PARTICIPATION"]
    assert sum(series_util) == Decimal("99.1753")
