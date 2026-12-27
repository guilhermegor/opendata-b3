"""Unit tests for the three readers of the BDI ``INDEXES`` table.

``_TABLE`` is a verbatim excerpt of the live response of session 2026-12-22: five of the 34
indexes with their three leaf tables (``IBOVESPA BR+`` came empty), keeping only the keys the
readers read. Each row is one position wider than its header.
"""

from __future__ import annotations

import copy
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.indexes_closing_evolution import (
    BDI_INDEXES_CLOSING_EVOLUTION,
    BDI_INDEXES_DAY_BEHAVIOR,
    BDI_INDEXES_SHARES_BEHAVIOR,
)
from opendata_b3.daily_bulletin import (
    BdiIndexesClosingEvolutionReader,
    BdiIndexesDayBehaviorReader,
    BdiIndexesSharesBehaviorReader,
)


_DATE = date(2026, 12, 22)
_TABLE = {
    "friendlyName": "Evolução dos Índices",
    "children": [
        {
            "friendlyName": "IBOVESPA",
            "children": [
                {
                    "friendlyName": "Comportamento no Dia",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "OpenPric"},
                        {"name": "MinPric"},
                        {"name": "MaxPric"},
                        {"name": "LastPric"},
                        {"name": "TradAvrgPric"},
                        {"name": "TradAvrgPricPond"},
                    ],
                    "values": [["IBOVESPA", 167336, 164591, 167336, 165944, 165339, 165422, None]],
                },
                {
                    "friendlyName": "Comportamento das Ações",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "ActNmbrHigh"},
                        {"name": "ActNmbrLow"},
                        {"name": "ActNmbrStbl"},
                        {"name": "NoNgttns"},
                        {"name": "Total"},
                        {"name": "MnmValueYear"},
                        {"name": "MxmValueYear"},
                    ],
                    "values": [
                        [
                            "IBOVESPA",
                            12,
                            64,
                            None,
                            None,
                            "76",
                            "160538 - 02 JAN",
                            "209066 - 09 OUT",
                            None,
                        ]
                    ],
                },
                {
                    "friendlyName": "Evolução dos Fechamentos",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "InDay"},
                        {"name": "Yesterday"},
                        {"name": "InTheWeek"},
                        {"name": "InWeek"},
                        {"name": "InTheMonth"},
                        {"name": "InMonth"},
                        {"name": "InTheYear"},
                        {"name": "InYear"},
                    ],
                    "values": [
                        [
                            "IBOVESPA",
                            -0.0086,
                            0.0141,
                            0.0054,
                            0.021400000000000002,
                            -0.0695,
                            -0.0026,
                            0.029900000000000003,
                            0.0493,
                            None,
                        ]
                    ],
                },
            ],
        },
        {
            "friendlyName": "IBRX100",
            "children": [
                {
                    "friendlyName": "Comportamento no Dia",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "OpenPric"},
                        {"name": "MinPric"},
                        {"name": "MaxPric"},
                        {"name": "LastPric"},
                        {"name": "TradAvrgPric"},
                        {"name": "TradAvrgPricPond"},
                    ],
                    "values": [["IBrX100", 70437, 69288, 70438, 69859, 69602, 69634, None]],
                },
                {
                    "friendlyName": "Comportamento das Ações",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "ActNmbrHigh"},
                        {"name": "ActNmbrLow"},
                        {"name": "ActNmbrStbl"},
                        {"name": "NoNgttns"},
                        {"name": "Total"},
                        {"name": "MnmValueYear"},
                        {"name": "MxmValueYear"},
                    ],
                    "values": [
                        [
                            "IBrX100",
                            19,
                            81,
                            None,
                            None,
                            "100",
                            "67756 - 02 JAN",
                            "88360 - 09 OUT",
                            None,
                        ]
                    ],
                },
                {
                    "friendlyName": "Evolução dos Fechamentos",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "InDay"},
                        {"name": "Yesterday"},
                        {"name": "InTheWeek"},
                        {"name": "InWeek"},
                        {"name": "InTheMonth"},
                        {"name": "InMonth"},
                        {"name": "InTheYear"},
                        {"name": "InYear"},
                    ],
                    "values": [
                        [
                            "IBrX100",
                            -0.008199999999999999,
                            0.014199999999999999,
                            0.0059,
                            0.022099999999999998,
                            -0.0682,
                            -0.0033,
                            0.0271,
                            0.046900000000000004,
                            None,
                        ]
                    ],
                },
            ],
        },
        {
            "friendlyName": "IBOVESPA BR+",
            "children": [
                {
                    "friendlyName": "Comportamento no Dia",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "OpenPric"},
                        {"name": "MinPric"},
                        {"name": "MaxPric"},
                        {"name": "LastPric"},
                        {"name": "TradAvrgPric"},
                        {"name": "TradAvrgPricPond"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "Comportamento das Ações",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "ActNmbrHigh"},
                        {"name": "ActNmbrLow"},
                        {"name": "ActNmbrStbl"},
                        {"name": "NoNgttns"},
                        {"name": "Total"},
                        {"name": "MnmValueYear"},
                        {"name": "MxmValueYear"},
                    ],
                    "values": [],
                },
                {
                    "friendlyName": "Evolução dos Fechamentos",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "InDay"},
                        {"name": "Yesterday"},
                        {"name": "InTheWeek"},
                        {"name": "InWeek"},
                        {"name": "InTheMonth"},
                        {"name": "InMonth"},
                        {"name": "InTheYear"},
                        {"name": "InYear"},
                    ],
                    "values": [],
                },
            ],
        },
        {
            "friendlyName": "BDRX",
            "children": [
                {
                    "friendlyName": "Comportamento no Dia",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "OpenPric"},
                        {"name": "MinPric"},
                        {"name": "MaxPric"},
                        {"name": "LastPric"},
                        {"name": "TradAvrgPric"},
                        {"name": "TradAvrgPricPond"},
                    ],
                    "values": [["BDRX", 28411, 28097, 28548, 28342, 28241, None, None]],
                },
                {
                    "friendlyName": "Comportamento das Ações",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "ActNmbrHigh"},
                        {"name": "ActNmbrLow"},
                        {"name": "ActNmbrStbl"},
                        {"name": "NoNgttns"},
                        {"name": "Total"},
                        {"name": "MnmValueYear"},
                        {"name": "MxmValueYear"},
                    ],
                    "values": [
                        [
                            "BDRX",
                            None,
                            None,
                            None,
                            None,
                            "134",
                            "22442 - 30 MAR",
                            "29548 - 12 NOV",
                            None,
                        ]
                    ],
                },
                {
                    "friendlyName": "Evolução dos Fechamentos",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "InDay"},
                        {"name": "Yesterday"},
                        {"name": "InTheWeek"},
                        {"name": "InWeek"},
                        {"name": "InTheMonth"},
                        {"name": "InMonth"},
                        {"name": "InTheYear"},
                        {"name": "InYear"},
                    ],
                    "values": [
                        [
                            "BDRX",
                            -0.0037,
                            0.0042,
                            0.0005,
                            0.0438,
                            0.0108,
                            -0.029900000000000003,
                            0.09609999999999999,
                            0.08259999999999999,
                            None,
                        ]
                    ],
                },
            ],
        },
        {
            "friendlyName": "AGFS",
            "children": [
                {
                    "friendlyName": "Comportamento no Dia",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "OpenPric"},
                        {"name": "MinPric"},
                        {"name": "MaxPric"},
                        {"name": "LastPric"},
                        {"name": "TradAvrgPric"},
                        {"name": "TradAvrgPricPond"},
                    ],
                    "values": [["IAGRO FFS B3", 1348, 1318, 1349, 1325, 1327, 1328, None]],
                },
                {
                    "friendlyName": "Comportamento das Ações",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "ActNmbrHigh"},
                        {"name": "ActNmbrLow"},
                        {"name": "ActNmbrStbl"},
                        {"name": "NoNgttns"},
                        {"name": "Total"},
                        {"name": "MnmValueYear"},
                        {"name": "MxmValueYear"},
                    ],
                    "values": [
                        [
                            "IAGRO FFS B3",
                            4,
                            20,
                            1,
                            None,
                            "25",
                            "1246 - 29 OUT",
                            "1709 - 20 OUT",
                            None,
                        ]
                    ],
                },
                {
                    "friendlyName": "Evolução dos Fechamentos",
                    "columns": [
                        {"name": "TckrSymb"},
                        {"name": "InDay"},
                        {"name": "Yesterday"},
                        {"name": "InTheWeek"},
                        {"name": "InWeek"},
                        {"name": "InTheMonth"},
                        {"name": "InMonth"},
                        {"name": "InTheYear"},
                        {"name": "InYear"},
                    ],
                    "values": [
                        [
                            "IAGRO FFS B3",
                            -0.018000000000000002,
                            0.005600000000000001,
                            -0.0125,
                            -0.001,
                            -0.1032,
                            -0.0398,
                            -0.114,
                            -0.0843,
                            None,
                        ]
                    ],
                },
            ],
        },
    ],
}
_CODES = ["IBOVESPA", "IBRX100", "BDRX", "AGFS"]
_READERS = [
    (BdiIndexesDayBehaviorReader, BDI_INDEXES_DAY_BEHAVIOR),
    (BdiIndexesSharesBehaviorReader, BDI_INDEXES_SHARES_BEHAVIOR),
    (BdiIndexesClosingEvolutionReader, BDI_INDEXES_CLOSING_EVOLUTION),
]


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


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_each_reader_picks_its_own_leaf_of_every_index(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type, cls_contract: object
) -> None:
    """One row per filled index, under its own layout; the empty index adds nothing."""
    _serve(monkeypatch, dict_table=_TABLE)

    df_out = cls_reader(_DATE).read()

    assert list(df_out.columns) == list(cls_contract.tuple_required) + list(
        cls_contract.PROVENANCE_COLUMNS
    )
    assert df_out["INDEX_CODE"].tolist() == _CODES


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_the_leaf_is_chosen_by_label_not_by_position(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type, cls_contract: object
) -> None:
    """Reordering the leaves changes nothing."""
    dict_table = copy.deepcopy(_TABLE)
    for dict_index in dict_table["children"]:
        dict_index["children"].reverse()
    _serve(monkeypatch, dict_table=dict_table)

    df_out = cls_reader(_DATE).read()

    assert df_out["INDEX_CODE"].tolist() == _CODES
    assert cls_contract.tuple_required[-1] in df_out.columns


@pytest.mark.parametrize("str_case", ["missing", "unknown", "repeated", "rows_on_the_index"])
def test_an_index_without_exactly_the_three_leaves_fails(
    monkeypatch: pytest.MonkeyPatch, *, str_case: str
) -> None:
    """No leaf is dropped in silence (synthetic changes over the real excerpt)."""
    dict_table = copy.deepcopy(_TABLE)
    dict_index = dict_table["children"][1]
    list_leaves = dict_index["children"]
    if str_case == "missing":
        list_leaves.pop()
    elif str_case == "unknown":
        list_leaves.append({**list_leaves[0], "friendlyName": "Outro"})
    elif str_case == "repeated":
        list_leaves.append(list_leaves[0])
    else:
        dict_index["values"] = [["x"]]
    _serve(monkeypatch, dict_table=dict_table)

    with pytest.raises(ValueError, match="three known tables"):
        BdiIndexesDayBehaviorReader(_DATE).read()


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_a_session_without_data_is_an_empty_contract_frame(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type, cls_contract: object
) -> None:
    """The tree is kept, every leaf without rows (synthetic emptying of the excerpt)."""
    dict_table = copy.deepcopy(_TABLE)
    for dict_index in dict_table["children"]:
        for dict_leaf in dict_index["children"]:
            dict_leaf["values"] = []
    _serve(monkeypatch, dict_table=dict_table)

    df_out = cls_reader(_DATE).read()

    assert df_out.empty
    assert list(df_out.columns[: len(cls_contract.tuple_required)]) == list(
        cls_contract.tuple_required
    )


def test_day_behavior_points_are_decimal_and_bdrx_has_no_weighted_average(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Three indexes send a ``TCKR_SYMB`` other than their label."""
    _serve(monkeypatch, dict_table=_TABLE)

    df_out = BdiIndexesDayBehaviorReader(_DATE).read().set_index("INDEX_CODE")

    assert df_out.loc["IBOVESPA", "LAST_PRIC"] == Decimal("165944")
    assert df_out.loc["IBRX100", "TCKR_SYMB"] == "IBrX100"
    assert df_out.loc["AGFS", "TCKR_SYMB"] == "IAGRO FFS B3"
    assert pd.isna(df_out.loc["BDRX", "TRAD_AVRG_PRIC_POND"])


def test_share_counts_may_be_null_and_the_year_extremes_stay_text(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``BDRX`` sent no count at all; the others add up to the total with null as zero."""
    _serve(monkeypatch, dict_table=_TABLE)

    df_out = BdiIndexesSharesBehaviorReader(_DATE).read().set_index("INDEX_CODE")

    list_counts = ["ACT_NMBR_HIGH", "ACT_NMBR_LOW", "ACT_NMBR_STBL", "NO_NGTTNS"]
    assert df_out.loc["BDRX", list_counts].isna().all()
    assert df_out.loc["BDRX", "TOTAL"] == 134  # sent as the text "134"
    assert df_out.loc["IBOVESPA", list_counts].isna().tolist() == [False, False, True, True]
    assert df_out.loc["IBOVESPA", list_counts].sum() == df_out.loc["IBOVESPA", "TOTAL"]
    assert df_out.loc["IBOVESPA", "MNM_VALUE_YEAR"] == "160538 - 02 JAN"


def test_closing_evolution_is_a_fraction_with_the_source_digits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """``IN_DAY`` matches the closes of 2026-12-21 and 2026-12-22; float noise is kept."""
    _serve(monkeypatch, dict_table=_TABLE)

    df_out = BdiIndexesClosingEvolutionReader(_DATE).read().set_index("INDEX_CODE")

    decimal_change = Decimal("165944") / Decimal("167388") - 1
    assert df_out.loc["IBOVESPA", "IN_DAY"] == Decimal("-0.0086")
    assert abs(decimal_change - df_out.loc["IBOVESPA", "IN_DAY"]) < Decimal("0.0001")
    assert str(df_out.loc["IBOVESPA", "IN_WEEK"]) == "0.021400000000000002"
