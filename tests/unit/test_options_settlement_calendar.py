"""Unit tests for the options settlement calendar reader.

The page shape is copied from the live page (2026-12-08): one table per year, header
``Mês / Dia / Detalhe``, ``dd/mm/yyyy`` days.
"""

from __future__ import annotations

import contextlib
import datetime
from pathlib import Path

import pandas as pd
import pytest
from served_downloads import fail_attempts, serve

from opendata_b3._internal.utils.retry import RetryPolicy
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_files import OptionsSettlementCalendarReader


def _table(list_rows: list[tuple[str, str, str]], *, str_header: str = "Mês|Dia|Detalhe") -> str:
    str_head = "".join(f"<th>{txt}</th>" for txt in str_header.split("|"))
    str_body = "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in list_rows
    )
    return f"<table><thead><tr>{str_head}</tr></thead><tbody>{str_body}</tbody></table>"


_ROW_IBOV = ("Janeiro", "16/01/2026", "Vencimento de opções sobre Ibovespa")
_ROW_STOCK = ("Janeiro", "14/01/2026", "Vencimento de opções sobre ações")
_ROW_NEXT = ("Janeiro", "13/01/2027", "Vencimento de opções sobre Ibovespa")


@pytest.fixture
def df_out_reads_every_year_with_real_dates() -> pd.DataFrame:
    """Arrange this case: both year tables are read; DIA is a day-first ``date``.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    str_html = "<h2>x</h2>" + _table([_ROW_IBOV, _ROW_STOCK]) + _table([_ROW_NEXT])
    return OptionsSettlementCalendarReader._to_frame(str_html)


def test_reads_every_year_columns_are_in_the_expected_order(
    df_out_reads_every_year_with_real_dates: pd.DataFrame,
) -> None:
    """Reads every year columns are in the expected order."""
    df_out = df_out_reads_every_year_with_real_dates
    assert list(df_out.columns) == ["MES", "DIA", "DETALHE"]


def test_reads_every_year_with_real_dates_dia_is_datetime_date_2026_1_16(
    df_out_reads_every_year_with_real_dates: pd.DataFrame,
) -> None:
    """Reads every year with real dates dia is datetime date 2026 1 16."""
    df_out = df_out_reads_every_year_with_real_dates
    assert df_out["DIA"].tolist() == [
        datetime.date(2026, 1, 16),
        datetime.date(2026, 1, 14),
        datetime.date(2027, 1, 13),
    ]


def test_read_detalhe_of_the_second_row_is_vencimento_de_op_es_sobre(
    df_out_reads_every_year_with_real_dates: pd.DataFrame,
) -> None:
    """Read detalhe of the second row is vencimento de op es sobre."""
    df_out = df_out_reads_every_year_with_real_dates
    assert df_out["DETALHE"].iloc[1] == "Vencimento de opções sobre ações"


def test_header_drift_raises() -> None:
    """A renamed header fails loudly instead of shifting columns."""
    with pytest.raises(ContractError, match="no table"):
        OptionsSettlementCalendarReader._to_frame(
            _table([_ROW_IBOV], str_header="Mês|Data|Detalhe")
        )


def test_bad_date_raises() -> None:
    """A ``Dia`` that is not dd/mm/yyyy is rejected."""
    with pytest.raises(ContractError, match="dd/mm/yyyy"):
        OptionsSettlementCalendarReader._to_frame(
            _table([("Janeiro", "2026-01-16", "Vencimento de opções sobre ações")])
        )


@pytest.fixture
def df_out_read_stamps_provenance(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Arrange this case: ``read`` downloads the page and appends the provenance columns.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Input of the arrangement.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    serve(monkeypatch, fn_body=lambda _url: _table([_ROW_IBOV]).encode("utf-8"))
    return OptionsSettlementCalendarReader().read()


def test_read_stamps_provenance_returns_1_rows(
    df_out_read_stamps_provenance: pd.DataFrame,
) -> None:
    """Read stamps provenance returns 1 rows."""
    df_out = df_out_read_stamps_provenance
    assert len(df_out) == 1


def test_read_adds_the_calendar_and_timestamp_columns(
    df_out_read_stamps_provenance: pd.DataFrame,
) -> None:
    """Read adds the calendar and timestamp columns."""
    df_out = df_out_read_stamps_provenance

    assert {"MES", "DIA", "DETALHE", "updated_at"} <= set(df_out.columns)


def test_raw_page_carries_the_source_key(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """The kept page does not take the name other HTML readers use."""
    serve(monkeypatch, fn_body=lambda _url: _table([_ROW_IBOV]).encode("utf-8"))
    OptionsSettlementCalendarReader(path_raw=tmp_path).read()

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "options_settlement_calendar_page.html"
    ]


def test_the_retry_policy_reaches_the_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader makes as many attempts as its policy says."""
    list_urls = fail_attempts(monkeypatch)
    cls_policy = RetryPolicy(int_max_attempts=5, float_base_wait_s=0.0)

    with contextlib.suppress(OSError):
        OptionsSettlementCalendarReader(cls_retry_policy=cls_policy).read()

    assert len(list_urls) == cls_policy.int_max_attempts
