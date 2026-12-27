"""Unit tests for the twelve trading-hours readers (``platforms`` section).

The fixtures under ``tests/fixtures/trading_hours/`` are the **tables** of the live B3 ``pt_br``
pages, saved 2026-12-08 with the page markup around them removed (spans, footnote ``<sup>`` markers
and the page's own irregularities, such as the ``--`` cell, are kept). The column names asserted
here are the page's pt-BR labels in UPPER_SNAKE.
"""

from __future__ import annotations

from pathlib import Path
import re
import unicodedata

import pandas as pd
import pytest

from opendata_b3._internal.config.contracts import TRADING_HOURS_STOCKS
from opendata_b3._internal.utils.html_table import parse_html_tables
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.platforms import (
    TradingHoursCommoditiesFuturesReader,
    TradingHoursCryptoFuturesReader,
    TradingHoursExchangeRateFuturesReader,
    TradingHoursExerciseBlockingOptionsAfterExerciseDateReader,
    TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader,
    TradingHoursOptionsExerciseReader,
    TradingHoursOtcReader,
    TradingHoursPmiFutureReader,
    TradingHoursRealDenominatedInterestRatesReader,
    TradingHoursStockIndexFuturesReader,
    TradingHoursStocksReader,
    TradingHoursUsdollarDenominatedInterestRatesFuturesReader,
)


_FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "trading_hours"
_CASES = [
    (TradingHoursStocksReader, "stocks.html", 9),
    (TradingHoursOptionsExerciseReader, "stocks.html", 2),
    (TradingHoursOtcReader, "otc.html", 1),
    (TradingHoursCommoditiesFuturesReader, "commodities.html", 24),
    (TradingHoursCryptoFuturesReader, "cryptoassets.html", 11),
    (TradingHoursExchangeRateFuturesReader, "foreign-exchange-and-dollar-spot.html", 42),
    (TradingHoursPmiFutureReader, "indices.html", 3),
    (TradingHoursStockIndexFuturesReader, "indices.html", 25),
    (TradingHoursRealDenominatedInterestRatesReader, "interest-rates.html", 15),
    (TradingHoursUsdollarDenominatedInterestRatesFuturesReader, "interest-rates.html", 12),
    (
        TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader,
        "exercise-and-blocking-of-options.html",
        9,
    ),
    (
        TradingHoursExerciseBlockingOptionsAfterExerciseDateReader,
        "exercise-and-blocking-of-options.html",
        31,
    ),
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, str_html: str) -> None:
    """Make the download seam write ``str_html`` instead of fetching.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.
    str_html : str
        The page the reader will "download".
    """

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        path_dest.write_text(str_html, encoding="utf-8")
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )


def _read(monkeypatch: pytest.MonkeyPatch, *, cls_reader: type, str_fixture: str):  # noqa: ANN202
    """Read a reader against a saved page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.
    cls_reader : type
        The reader class.
    str_fixture : str
        File name under the fixtures folder.

    Returns
    -------
    pandas.DataFrame
        What the reader returns.
    """
    _serve(monkeypatch, str_html=(_FIXTURES / str_fixture).read_text(encoding="utf-8"))
    return cls_reader().read()


@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_read_returns_the_declared_columns_and_every_row(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type, str_fixture: str, int_rows: int
) -> None:
    """Every reader gives its contract columns, in order, one row per page row."""
    df_out = _read(monkeypatch, cls_reader=cls_reader, str_fixture=str_fixture)

    assert len(df_out) == int_rows
    assert list(df_out.columns[: len(cls_reader.cls_contract.tuple_required)]) == list(
        cls_reader.cls_contract.tuple_required
    )
    assert [str_name for str_name, _ in cls_reader.list_columns] == list(
        cls_reader.cls_contract.tuple_required[:-1]
    )
    assert cls_reader.cls_contract.tuple_required[-1] == "INFERIDO_NOTAS_DE_RODAPE"
    assert {"url", "updated_at"} <= set(df_out.columns)


def test_stocks_keeps_the_after_market_windows(monkeypatch: pytest.MonkeyPatch) -> None:
    """The three After-Market windows are columns, with their times."""
    df_out = _read(monkeypatch, cls_reader=TradingHoursStocksReader, str_fixture="stocks.html")

    df_spot = df_out.iloc[0]
    assert df_spot["NEGOCIACAO_INICIO"] == "10:00"
    assert df_spot["CALL_DE_FECHAMENTO_FIM"] == "18:00"
    assert df_spot["AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_INICIO"] == "18:25"
    assert df_spot["AFTER_MARKET_CANCELAMENTO_DE_OFERTAS_FIM"] == "18:45"
    assert df_spot["INFERIDO_NOTAS_DE_RODAPE"] is pd.NA
    df_options = df_out[df_out["MERCADO"] == "Mercado de opções"].iloc[0]
    assert df_options["INFERIDO_NOTAS_DE_RODAPE"] == "MERCADO:2"


def test_dashes_become_na_and_footnote_markers_leave_the_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A dash is not a time; ``09:00(1)`` is the time ``09:00`` with note 1."""
    df_out = _read(
        monkeypatch,
        cls_reader=TradingHoursCommoditiesFuturesReader,
        str_fixture="commodities.html",
    )

    df_icf = df_out[df_out["CODIGO"] == "FUT ICF"].iloc[0]
    assert df_icf["NEGOCIACAO_NORMAL_INICIO"] == "09:00"
    assert df_icf["NEGOCIACAO_NORMAL_FIM"] == "16:00"
    assert df_icf["NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_FIM"] == "18:00"
    assert df_icf["INFERIDO_NOTAS_DE_RODAPE"] == (
        "NEGOCIACAO_NORMAL_INICIO:1;NEGOCIACAO_NORMAL_FIM:2;"
        "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO:1"
    )


@pytest.mark.parametrize(
    "cls_reader",
    [
        TradingHoursExchangeRateFuturesReader,
        TradingHoursPmiFutureReader,
        TradingHoursStockIndexFuturesReader,
    ],
)
def test_derivatives_keep_extended_and_after_hours(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type
) -> None:
    """The extended-hours (T+0) and after-hours (T+1) pairs the old reader dropped exist."""
    str_fixture = {
        TradingHoursExchangeRateFuturesReader: "foreign-exchange-and-dollar-spot.html",
        TradingHoursPmiFutureReader: "indices.html",
        TradingHoursStockIndexFuturesReader: "indices.html",
    }[cls_reader]

    df_out = _read(monkeypatch, cls_reader=cls_reader, str_fixture=str_fixture)

    for str_col in (
        "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO",
        "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_FIM",
        "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO",
        "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_FIM",
    ):
        assert str_col in df_out.columns
    # The foreign-exchange page prints a dash in every one of these cells today; the columns must
    # still exist, and the two index tables do have times in them.
    if cls_reader is not TradingHoursExchangeRateFuturesReader:
        assert (
            df_out[
                [
                    "NEGOCIACAO_ESTENDIDA_PREGAO_D_0_INICIO",
                    "NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO",
                ]
            ]
            .notna()
            .any()
            .any()
        )


def test_exercise_windows_stay_text(monkeypatch: pytest.MonkeyPatch) -> None:
    """A range or ``Automatic`` is kept as written, not parsed as a time."""
    df_before = _read(
        monkeypatch,
        cls_reader=TradingHoursExerciseBlockingOptionsBeforeExerciseDateReader,
        str_fixture="exercise-and-blocking-of-options.html",
    )
    df_after = _read(
        monkeypatch,
        cls_reader=TradingHoursExerciseBlockingOptionsAfterExerciseDateReader,
        str_fixture="exercise-and-blocking-of-options.html",
    )

    assert df_before["EXERCICIO"].iloc[0] == "9:00 às 15:15"
    assert "Automático" in set(df_after["EXERCICIO"])
    assert df_after["COMPRA_PARA_BLOQUEIO_TITULARIDADE"].isna().all()


def test_a_renamed_header_fails_instead_of_shifting_columns(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """If B3 renames a header, the read fails and names the column."""
    str_html = (_FIXTURES / "commodities.html").read_text(encoding="utf-8")
    _serve(
        monkeypatch,
        str_html=str_html.replace("Negociação After-hours (pregão D+1)", "Sessão noturna"),
    )

    with pytest.raises(ContractError, match="NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_INICIO"):
        TradingHoursCommoditiesFuturesReader().read()


def test_a_missing_table_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    """A page without the declared table is a contract error, not an empty frame."""
    _serve(monkeypatch, str_html="<html><body><p>moved</p></body></html>")

    with pytest.raises(ContractError, match="missing"):
        TradingHoursStocksReader().read()


def test_html_parser_expands_spans_and_splits_markers() -> None:
    """``rowspan``/``colspan`` fill the grid; ``<sup>`` and trailing ``(n)`` become notes."""
    str_html = (
        "<table><tr><th rowspan='2'>A<sup>1</sup></th><th colspan='2'>B</th></tr>"
        "<tr><td>x</td><td>y(2)(3)</td></tr></table>"
    )

    list_rows = parse_html_tables(str_html)[0].list_rows

    assert [cell.str_text for cell in list_rows[0]] == ["A", "B", "B"]
    assert [cell.str_text for cell in list_rows[1]] == ["A", "x", "y"]
    assert list_rows[0][0].tuple_notes == ("1",)
    assert list_rows[1][2].tuple_notes == ("2", "3")


def test_contract_is_full_column_and_ends_in_notes() -> None:
    """Every trading-hours contract is pinned to the whole table plus ``notes``."""
    assert TRADING_HOURS_STOCKS.bool_full_column
    assert TRADING_HOURS_STOCKS.tuple_required[-1] == "INFERIDO_NOTAS_DE_RODAPE"


def _upper_snake(str_label: str) -> str:
    """Slug a B3 label the way the owner rule says: accents stripped, UPPER_SNAKE.

    Parameters
    ----------
    str_label : str
        A header path as the page prints it.

    Returns
    -------
    str
        The label as a column name.
    """
    str_ascii = unicodedata.normalize("NFKD", str_label).encode("ascii", "ignore").decode()
    return re.sub(r"[^A-Z0-9]+", "_", str_ascii.upper()).strip("_")


@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_column_names_are_the_pages_own_labels(
    cls_reader: type, *, str_fixture: str, int_rows: int
) -> None:
    """Every name is the UPPER_SNAKE of its pt-BR header path; a repeated path takes ``_2``."""
    dict_seen: dict[str, int] = {}
    for str_name, str_path in cls_reader.list_columns:
        str_expected = _upper_snake(str_path) if str_path is not None else "MERCADO"
        dict_seen[str_expected] = dict_seen.get(str_expected, 0) + 1
        if dict_seen[str_expected] > 1:
            str_expected = f"{str_expected}_{dict_seen[str_expected]}"
        assert str_name == str_expected


def test_a_double_dash_cell_is_not_applicable(monkeypatch: pytest.MonkeyPatch) -> None:
    """The interest-rate page prints ``--`` once; like ``-`` it means no such window."""
    df_out = _read(
        monkeypatch,
        cls_reader=TradingHoursRealDenominatedInterestRatesReader,
        str_fixture="interest-rates.html",
    )

    df_di1 = df_out[df_out["CODIGO"] == "FUT DI1"].iloc[0]
    assert df_di1["CANCELAMENTO_DE_OFERTAS_INICIO_2"] is pd.NA


def test_raw_pages_of_two_tables_are_kept_apart(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """Two trading-hours tables in one directory keep their own page."""
    for cls_reader, str_fixture, _ in _CASES[:2]:
        _serve(monkeypatch, str_html=(_FIXTURES / str_fixture).read_text(encoding="utf-8"))
        cls_reader(path_raw=tmp_path).read()

    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(
        f"{cls_reader.str_source_key}_page.html" for cls_reader, _, _ in _CASES[:2]
    )
