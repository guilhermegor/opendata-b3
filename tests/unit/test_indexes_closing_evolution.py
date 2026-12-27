"""Unit tests for the three readers of the BDI ``INDEXES`` table.

``_TABLE`` is a verbatim excerpt of the live response of session 2026-12-22: five of the 34
indexes with their three leaf tables (``IBOVESPA BR+`` came empty), keeping only the keys the
readers read. Each row is one position wider than its header.

One value of the excerpt is sent as the text ``134``.
"""

from __future__ import annotations

import copy
from datetime import date
from decimal import Decimal
import json

from _downloads import serve_downloads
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
    serve_downloads(
        monkeypatch, fn_answer=lambda _url: json.dumps({"table": dict_table}).encode("utf-8")
    )


@pytest.fixture
def df_out_each_reader_picks_its_own_leaf(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type
) -> pd.DataFrame:
    """Arrange the case below.

    One row per filled index, under its own layout; the empty index adds nothing.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    cls_reader : type
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, dict_table=_TABLE)
    return cls_reader(_DATE).read()


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_each_reader_picks_its_own_leaf_of_every_index_with_the_columns_in_order(
    df_out_each_reader_picks_its_own_leaf: pd.DataFrame, *, cls_contract: object, cls_reader: type
) -> None:
    """Each reader picks its own leaf of every index with the columns in order."""
    df_out = df_out_each_reader_picks_its_own_leaf

    assert list(df_out.columns) == list(cls_contract.tuple_required) + list(
        cls_contract.PROVENANCE_COLUMNS
    )


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_each_reader_picks_its_own_leaf_of_every_index_with_the_index_code_values(
    df_out_each_reader_picks_its_own_leaf: pd.DataFrame, *, cls_reader: type, cls_contract: object
) -> None:
    """Each reader picks its own leaf of every index with the index code values."""
    df_out = df_out_each_reader_picks_its_own_leaf

    assert df_out["INDEX_CODE"].tolist() == _CODES


def _reverse_leaves(dict_index: dict) -> dict:
    """Return ``dict_index`` with its leaf tables in the opposite order.

    Parameters
    ----------
    dict_index : dict
        One index node of the payload.

    Returns
    -------
    dict
        The reordered node.
    """
    return {**dict_index, "children": dict_index["children"][::-1]}


@pytest.fixture
def df_out_the_leaf_is_chosen_by_label(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type
) -> pd.DataFrame:
    """Arrange this case: reordering the leaves changes nothing.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    cls_reader : type
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    dict_table = copy.deepcopy(_TABLE)
    dict_table["children"] = list(map(_reverse_leaves, dict_table["children"]))
    _serve(monkeypatch, dict_table=dict_table)
    return cls_reader(_DATE).read()


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_the_leaf_is_chosen_by_label_not_by_position_with_the_index_code_values(
    df_out_the_leaf_is_chosen_by_label: pd.DataFrame, *, cls_reader: type, cls_contract: object
) -> None:
    """The leaf is chosen by label not by position with the index code values."""
    df_out = df_out_the_leaf_is_chosen_by_label

    assert df_out["INDEX_CODE"].tolist() == _CODES


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_the_leaf_is_chosen_by_label_not_by_checking_contract_tuple_required_1(
    df_out_the_leaf_is_chosen_by_label: pd.DataFrame, *, cls_contract: object, cls_reader: type
) -> None:
    """The leaf is chosen by label not by checking contract tuple required 1."""
    df_out = df_out_the_leaf_is_chosen_by_label

    assert cls_contract.tuple_required[-1] in df_out.columns


_BROKEN_INDEXES = {
    "missing": lambda dict_index: {"children": dict_index["children"][:-1]},
    "unknown": lambda dict_index: {
        "children": [
            *dict_index["children"],
            {**dict_index["children"][0], "friendlyName": "Outro"},
        ]
    },
    "repeated": lambda dict_index: {
        "children": [*dict_index["children"], dict_index["children"][0]]
    },
    "rows_on_the_index": lambda _dict_index: {"values": [["x"]]},
}


@pytest.mark.parametrize("str_case", list(_BROKEN_INDEXES))
def test_an_index_without_exactly_the_three_leaves_fails(
    monkeypatch: pytest.MonkeyPatch, *, str_case: str
) -> None:
    """No leaf is dropped in silence (synthetic changes over the real excerpt)."""
    dict_table = copy.deepcopy(_TABLE)
    dict_index = dict_table["children"][1]
    dict_index.update(_BROKEN_INDEXES[str_case](dict_index))
    _serve(monkeypatch, dict_table=dict_table)

    with pytest.raises(ValueError, match="three known tables"):
        BdiIndexesDayBehaviorReader(_DATE).read()


def _without_rows(dict_index: dict) -> dict:
    """Return ``dict_index`` with every leaf table emptied.

    Parameters
    ----------
    dict_index : dict
        One index node of the payload.

    Returns
    -------
    dict
        The emptied node.
    """
    return {**dict_index, "children": [{**d, "values": []} for d in dict_index["children"]]}


@pytest.fixture
def df_out_a_session_without_data_is_an(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type
) -> pd.DataFrame:
    """Arrange the case below.

    The tree is kept, every leaf without rows (synthetic emptying of the excerpt).

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    cls_reader : type
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    dict_table = copy.deepcopy(_TABLE)
    dict_table["children"] = list(map(_without_rows, dict_table["children"]))
    _serve(monkeypatch, dict_table=dict_table)
    return cls_reader(_DATE).read()


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_a_session_without_data_has_no_rows(
    df_out_a_session_without_data_is_an: pd.DataFrame, *, cls_reader: type, cls_contract: object
) -> None:
    """A session without data has no rows."""
    df_out = df_out_a_session_without_data_is_an

    assert df_out.empty


@pytest.mark.parametrize(("cls_reader", "cls_contract"), _READERS)
def test_a_session_without_data_keeps_the_contract_columns(
    df_out_a_session_without_data_is_an: pd.DataFrame, *, cls_contract: object, cls_reader: type
) -> None:
    """A session without data keeps the contract columns."""
    df_out = df_out_a_session_without_data_is_an

    assert list(df_out.columns[: len(cls_contract.tuple_required)]) == list(
        cls_contract.tuple_required
    )


@pytest.fixture
def df_out_day_behavior_points_are_decimal_and(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: three indexes send a ``TCKR_SYMB`` other than their label.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    _serve(monkeypatch, dict_table=_TABLE)
    return BdiIndexesDayBehaviorReader(_DATE).read().set_index("INDEX_CODE")


def test_day_behavior_points_are_decimal_and_bdrx_has_no_with_last_pric_in_ibovespa(
    df_out_day_behavior_points_are_decimal_and: pd.DataFrame,
) -> None:
    """Day behavior points are decimal and bdrx has no with last pric in ibovespa."""
    df_out = df_out_day_behavior_points_are_decimal_and

    assert df_out.loc["IBOVESPA", "LAST_PRIC"] == Decimal("165944")


def test_day_behavior_points_are_decimal_and_bdrx_has_no_with_tckr_symb_in_ibrx100(
    df_out_day_behavior_points_are_decimal_and: pd.DataFrame,
) -> None:
    """Day behavior points are decimal and bdrx has no with tckr symb in ibrx100."""
    df_out = df_out_day_behavior_points_are_decimal_and

    assert df_out.loc["IBRX100", "TCKR_SYMB"] == "IBrX100"


def test_day_behavior_points_are_decimal_and_bdrx_has_no_with_tckr_symb_in_agfs(
    df_out_day_behavior_points_are_decimal_and: pd.DataFrame,
) -> None:
    """Day behavior points are decimal and bdrx has no with tckr symb in agfs."""
    df_out = df_out_day_behavior_points_are_decimal_and

    assert df_out.loc["AGFS", "TCKR_SYMB"] == "IAGRO FFS B3"


def test_day_behavior_points_are_decimal_with_missing_trad_avrg_pric_pond_in_bdrx(
    df_out_day_behavior_points_are_decimal_and: pd.DataFrame,
) -> None:
    """Day behavior points are decimal with missing trad avrg pric pond in bdrx."""
    df_out = df_out_day_behavior_points_are_decimal_and

    assert pd.isna(df_out.loc["BDRX", "TRAD_AVRG_PRIC_POND"])


@pytest.fixture
def arranged_share_counts_may_be_null_and(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    ``BDRX`` sent no count at all; the others add up to the total with null as zero.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_out, list_counts, as arranged.
    """
    _serve(monkeypatch, dict_table=_TABLE)
    df_out = BdiIndexesSharesBehaviorReader(_DATE).read().set_index("INDEX_CODE")
    list_counts = ["ACT_NMBR_HIGH", "ACT_NMBR_LOW", "ACT_NMBR_STBL", "NO_NGTTNS"]
    return df_out, list_counts


def test_share_counts_may_be_null_and_the_year_extremes_with_list_counts_in_bdrx(
    arranged_share_counts_may_be_null_and: tuple,
) -> None:
    """Share counts may be null and the year extremes with list counts in bdrx."""
    df_out, list_counts = arranged_share_counts_may_be_null_and

    assert df_out.loc["BDRX", list_counts].isna().all()


def test_share_counts_may_be_null_and_the_year_extremes_stay_text_with_total_in_bdrx(
    arranged_share_counts_may_be_null_and: tuple,
) -> None:
    """Share counts may be null and the year extremes stay text with total in bdrx."""
    df_out, _ = arranged_share_counts_may_be_null_and

    assert df_out.loc["BDRX", "TOTAL"] == 134


def test_share_counts_may_be_null_and_the_year_extremes_with_the_list_counts_values(
    arranged_share_counts_may_be_null_and: tuple,
) -> None:
    """Share counts may be null and the year extremes with the list counts values."""
    df_out, list_counts = arranged_share_counts_may_be_null_and

    assert df_out.loc["IBOVESPA", list_counts].isna().tolist() == [False, False, True, True]


def test_share_counts_may_be_null_and_with_total_list_counts_in_ibovespa_ibovespa(
    arranged_share_counts_may_be_null_and: tuple,
) -> None:
    """Share counts may be null and with total list counts in ibovespa ibovespa."""
    df_out, list_counts = arranged_share_counts_may_be_null_and

    assert df_out.loc["IBOVESPA", list_counts].sum() == df_out.loc["IBOVESPA", "TOTAL"]


def test_share_counts_may_be_null_and_the_year_with_mnm_value_year_in_ibovespa(
    arranged_share_counts_may_be_null_and: tuple,
) -> None:
    """Share counts may be null and the year with mnm value year in ibovespa."""
    df_out, _ = arranged_share_counts_may_be_null_and

    assert df_out.loc["IBOVESPA", "MNM_VALUE_YEAR"] == "160538 - 02 JAN"


@pytest.fixture
def arranged_closing_evolution_is_a_fraction_with(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange the case below.

    ``IN_DAY`` matches the closes of 2026-12-21 and 2026-12-22; float noise is kept.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_out, decimal_change, as arranged.
    """
    _serve(monkeypatch, dict_table=_TABLE)
    df_out = BdiIndexesClosingEvolutionReader(_DATE).read().set_index("INDEX_CODE")
    decimal_change = Decimal("165944") / Decimal("167388") - 1
    return df_out, decimal_change


def test_closing_evolution_is_a_fraction_with_the_source_with_in_day_in_ibovespa(
    arranged_closing_evolution_is_a_fraction_with: tuple,
) -> None:
    """Closing evolution is a fraction with the source with in day in ibovespa."""
    df_out, _ = arranged_closing_evolution_is_a_fraction_with

    assert df_out.loc["IBOVESPA", "IN_DAY"] == Decimal("-0.0086")


def test_closing_evolution_is_a_fraction_with_the_source_with_in_day_in_ibovespa_2(
    arranged_closing_evolution_is_a_fraction_with: tuple,
) -> None:
    """Closing evolution is a fraction with the source with in day in ibovespa 2."""
    df_out, decimal_change = arranged_closing_evolution_is_a_fraction_with

    assert abs(decimal_change - df_out.loc["IBOVESPA", "IN_DAY"]) < Decimal("0.0001")


def test_closing_evolution_is_a_fraction_with_the_source_with_in_week_in_ibovespa(
    arranged_closing_evolution_is_a_fraction_with: tuple,
) -> None:
    """Closing evolution is a fraction with the source with in week in ibovespa."""
    df_out, _ = arranged_closing_evolution_is_a_fraction_with

    assert str(df_out.loc["IBOVESPA", "IN_WEEK"]) == "0.021400000000000002"
