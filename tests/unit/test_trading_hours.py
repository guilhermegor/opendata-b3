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


@pytest.fixture
def df_out_read_returns_the_declared_columns_and(
    monkeypatch: pytest.MonkeyPatch, *, cls_reader: type, str_fixture: str
) -> pd.DataFrame:
    """Arrange this case: every reader gives its contract columns, in order, one row per page row.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.
    cls_reader : type
        Input of the arrangement.
    str_fixture : str
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    return _read(monkeypatch, cls_reader=cls_reader, str_fixture=str_fixture)


@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_read_returns_the_declared_columns_and_every_row_counting_out(
    df_out_read_returns_the_declared_columns_and: pd.DataFrame,
    *,
    int_rows: int,
    cls_reader: type,
    str_fixture: str,
) -> None:
    """Read returns the declared columns and every row counting out."""
    df_out = df_out_read_returns_the_declared_columns_and

    assert len(df_out) == int_rows


@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_read_returns_the_declared_columns_and_every_row_with_the_columns_in_order(
    df_out_read_returns_the_declared_columns_and: pd.DataFrame,
    *,
    cls_reader: type,
    int_rows: int,
    str_fixture: str,
) -> None:
    """Read returns the declared columns and every row with the columns in order."""
    df_out = df_out_read_returns_the_declared_columns_and

    assert list(df_out.columns[: len(cls_reader.cls_contract.tuple_required)]) == list(
        cls_reader.cls_contract.tuple_required
    )


@pytest.mark.usefixtures("df_out_read_returns_the_declared_columns_and")
@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_read_returns_the_declared_columns_and_every_checking_str_name_for_str_name(
    cls_reader: type, *, int_rows: int, str_fixture: str
) -> None:
    """Read returns the declared columns and every checking str name for str name."""
    assert [str_name for str_name, _ in cls_reader.list_columns] == list(
        cls_reader.cls_contract.tuple_required[:-1]
    )


@pytest.mark.usefixtures("df_out_read_returns_the_declared_columns_and")
@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_read_returns_the_declared_checking_reader_cls_contract_tuple_required(
    cls_reader: type, *, int_rows: int, str_fixture: str
) -> None:
    """Read returns the declared checking reader cls contract tuple required."""
    assert cls_reader.cls_contract.tuple_required[-1] == "INFERIDO_NOTAS_DE_RODAPE"


@pytest.mark.parametrize(("cls_reader", "str_fixture", "int_rows"), _CASES)
def test_read_returns_the_declared_columns_and_every_row_with_the_url(
    df_out_read_returns_the_declared_columns_and: pd.DataFrame,
    *,
    cls_reader: type,
    int_rows: int,
    str_fixture: str,
) -> None:
    """Read returns the declared columns and every row with the url."""
    df_out = df_out_read_returns_the_declared_columns_and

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


@pytest.fixture
def df_icf_dashes_become_na_and_footnote_markers(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: a dash is not a time; ``09:00(1)`` is the time ``09:00`` with note 1.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_icf, as arranged.
    """
    df_out = _read(
        monkeypatch,
        cls_reader=TradingHoursCommoditiesFuturesReader,
        str_fixture="commodities.html",
    )
    return df_out[df_out["CODIGO"] == "FUT ICF"].iloc[0]


def test_dashes_become_na_and_footnote_markers_leave_with_negociacao_normal_inicio(
    df_icf_dashes_become_na_and_footnote_markers: pd.DataFrame,
) -> None:
    """Dashes become na and footnote markers leave with negociacao normal inicio."""
    df_icf = df_icf_dashes_become_na_and_footnote_markers

    assert df_icf["NEGOCIACAO_NORMAL_INICIO"] == "09:00"


def test_dashes_become_na_and_footnote_markers_leave_the_with_negociacao_normal_fim(
    df_icf_dashes_become_na_and_footnote_markers: pd.DataFrame,
) -> None:
    """Dashes become na and footnote markers leave the with negociacao normal fim."""
    df_icf = df_icf_dashes_become_na_and_footnote_markers

    assert df_icf["NEGOCIACAO_NORMAL_FIM"] == "16:00"


def test_dashes_become_na_and_footnote_markers_with_negociacao_after_hours_pregao(
    df_icf_dashes_become_na_and_footnote_markers: pd.DataFrame,
) -> None:
    """Dashes become na and footnote markers with negociacao after hours pregao."""
    df_icf = df_icf_dashes_become_na_and_footnote_markers

    assert df_icf["NEGOCIACAO_AFTER_HOURS_PREGAO_D_1_FIM"] == "18:00"


def test_dashes_become_na_and_footnote_markers_leave_with_inferido_notas_de_rodape(
    df_icf_dashes_become_na_and_footnote_markers: pd.DataFrame,
) -> None:
    """Dashes become na and footnote markers leave with inferido notas de rodape."""
    df_icf = df_icf_dashes_become_na_and_footnote_markers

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


@pytest.fixture
def arranged_exercise_windows_stay_text(monkeypatch: pytest.MonkeyPatch) -> tuple:
    """Arrange this case: a range or ``Automatic`` is kept as written, not parsed as a time.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    tuple
        df_before, df_after, as arranged.
    """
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
    return df_before, df_after


def test_exercise_windows_stay_text_with_exercicio_of_the_first_row(
    arranged_exercise_windows_stay_text: tuple,
) -> None:
    """Exercise windows stay text with exercicio of the first row."""
    df_before, _ = arranged_exercise_windows_stay_text

    assert df_before["EXERCICIO"].iloc[0] == "9:00 às 15:15"


def test_exercise_windows_stay_text_with_exercicio(
    arranged_exercise_windows_stay_text: tuple,
) -> None:
    """Exercise windows stay text with exercicio."""
    _, df_after = arranged_exercise_windows_stay_text

    assert "Automático" in set(df_after["EXERCICIO"])


def test_exercise_windows_stay_text_with_compra_para_bloqueio_titularidade(
    arranged_exercise_windows_stay_text: tuple,
) -> None:
    """Exercise windows stay text with compra para bloqueio titularidade."""
    _, df_after = arranged_exercise_windows_stay_text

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


@pytest.fixture
def list_rows_html_parser_expands_spans_and_splits() -> list:
    """Arrange the case below.

    ``rowspan``/``colspan`` fill the grid; ``<sup>`` and trailing ``(n)`` become notes.

    Returns
    -------
    list
        list_rows, as arranged.
    """
    str_html = (
        "<table><tr><th rowspan='2'>A<sup>1</sup></th><th colspan='2'>B</th></tr>"
        "<tr><td>x</td><td>y(2)(3)</td></tr></table>"
    )
    return parse_html_tables(str_html)[0].list_rows


def test_html_parser_expands_spans_and_splits_checking_cell_str_text_for_cell(
    list_rows_html_parser_expands_spans_and_splits: list,
) -> None:
    """Html parser expands spans and splits checking cell str text for cell."""
    list_rows = list_rows_html_parser_expands_spans_and_splits

    assert [cell.str_text for cell in list_rows[0]] == ["A", "B", "B"]


def test_html_parser_expands_spans_and_splits_checking_cell_str_text_for_cell_2(
    list_rows_html_parser_expands_spans_and_splits: list,
) -> None:
    """Html parser expands spans and splits checking cell str text for cell 2."""
    list_rows = list_rows_html_parser_expands_spans_and_splits

    assert [cell.str_text for cell in list_rows[1]] == ["A", "x", "y"]


def test_html_parser_expands_spans_and_splits_markers_checking_rows_0_0_tuple_notes(
    list_rows_html_parser_expands_spans_and_splits: list,
) -> None:
    """Html parser expands spans and splits markers checking rows 0 0 tuple notes."""
    list_rows = list_rows_html_parser_expands_spans_and_splits

    assert list_rows[0][0].tuple_notes == ("1",)


def test_html_parser_expands_spans_and_splits_markers_checking_rows_1_2_tuple_notes(
    list_rows_html_parser_expands_spans_and_splits: list,
) -> None:
    """Html parser expands spans and splits markers checking rows 1 2 tuple notes."""
    list_rows = list_rows_html_parser_expands_spans_and_splits

    assert list_rows[1][2].tuple_notes == ("2", "3")


def test_contract_is_full_column_and_ends_in_with_trading_hours_stocks_bool_full() -> None:
    """Contract is full column and ends in with trading hours stocks bool full."""
    assert TRADING_HOURS_STOCKS.bool_full_column


def test_contract_is_full_column_and_checking_trading_hours_stocks_tuple_required() -> None:
    """Contract is full column and checking trading hours stocks tuple required."""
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
