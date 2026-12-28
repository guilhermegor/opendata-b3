"""Unit tests for the *Pesquisa por pregão* update time series reader.

The page shape is copied from the live page (2026-12-09): two tables, header ``<group> / <group> /
Data / Atualização``, ``dd/mm/yy HH:MM`` refresh stamps.
"""

from __future__ import annotations

import contextlib
import datetime
import hashlib
import logging

import pandas as pd
import pytest
from served_downloads import fail_attempts, serve

from opendata_b3._internal.utils.retry import RetryPolicy
from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_files import UpdatesSearchByTradingSessionUpdateTimeSeriesReader as Reader
from opendata_b3.market_files.updates_search_by_trading_session_update_time_series import (
    SEARCH_BY_TRADING_SESSION_URL,
)


def _table(
    str_group: str, *, list_rows: list[tuple[str, str]], str_tail: str = "Data|Atualização"
) -> str:
    str_head = f'<th colspan="2">{str_group}</th>' + "".join(
        f"<th>{txt}</th>" for txt in str_tail.split("|")
    )
    str_body = "".join(
        f"<tr><td></td><td><span>{name}</span></td><td>x</td><td>{stamp}</td></tr>"
        for name, stamp in list_rows
    )
    return f"<table><thead><tr>{str_head}</tr></thead><tbody>{str_body}</tbody></table>"


_ROW_A = ("Arquivo de Índices", "09/12/26 18:27")
_ROW_B = ("Cenários do Tipo Spot", "01/04/22 02:20")


@pytest.fixture
def df_out_reads_both_tables_with_datetimes() -> pd.DataFrame:
    """Arrange the case below.

    Both tables are read; the group comes from the header, the stamp is a datetime.

    Returns
    -------
    pd.DataFrame
        df_out, as arranged.
    """
    str_html = _table("Arquivos - Clearing B3", list_rows=[_ROW_A]) + _table(
        "Cenários de risco", list_rows=[_ROW_B]
    )
    return Reader._to_frame(str_html)


def test_reads_both_tables_columns_are_in_the_expected_order(
    df_out_reads_both_tables_with_datetimes: pd.DataFrame,
) -> None:
    """Reads both tables columns are in the expected order."""
    df_out = df_out_reads_both_tables_with_datetimes
    assert list(df_out.columns) == ["INFERIDO_GRUPO", "ARQUIVOS_CLEARING_B3", "ATUALIZACAO"]


def test_reads_both_tables_with_datetimes_inferido_grupo_is_2_values(
    df_out_reads_both_tables_with_datetimes: pd.DataFrame,
) -> None:
    """Reads both tables with datetimes inferido grupo is 2 values."""
    df_out = df_out_reads_both_tables_with_datetimes
    assert df_out["INFERIDO_GRUPO"].tolist() == ["Arquivos - Clearing B3", "Cenários de risco"]


def test_both_file_names_are_read_in_order(
    df_out_reads_both_tables_with_datetimes: pd.DataFrame,
) -> None:
    """Both file names are read in order."""
    df_out = df_out_reads_both_tables_with_datetimes
    assert df_out["ARQUIVOS_CLEARING_B3"].tolist() == [_ROW_A[0], _ROW_B[0]]


@pytest.mark.parametrize(
    ("int_row", "expected", "expected_2", "expected_3", "expected_4", "expected_5"),
    [(0, 2026, 12, 9, 18, 27), (1, 2022, 4, 1, 2, 20)],
)
def test_reads_both_tables_with_datetimes_reads_each_expected_value(
    df_out_reads_both_tables_with_datetimes: pd.DataFrame,
    *,
    int_row: int,
    expected: object,
    expected_2: object,
    expected_3: object,
    expected_4: object,
    expected_5: object,
) -> None:
    """Reads both tables with datetimes reads each expected value."""
    df_out = df_out_reads_both_tables_with_datetimes
    assert df_out["ATUALIZACAO"].iloc[int_row] == datetime.datetime(
        expected, expected_2, expected_3, expected_4, expected_5
    )


def test_header_drift_raises() -> None:
    """A renamed header fails loudly instead of reading the wrong cells."""
    with pytest.raises(ContractError, match="expected 2 tables"):
        Reader._to_frame(_table("G", list_rows=[_ROW_A], str_tail="Data|Última"))


def test_one_drifted_table_raises() -> None:
    """A single reshaped table fails the read instead of silently vanishing."""
    str_html = _table("G1", list_rows=[_ROW_A]) + _table(
        "G2", list_rows=[_ROW_B], str_tail="Data|Última"
    )
    with pytest.raises(ContractError, match="found 1"):
        Reader._to_frame(str_html)


def test_extra_table_raises() -> None:
    """A third matching table is not absorbed as file rows."""
    str_html = (
        _table("G1", list_rows=[_ROW_A])
        + _table("G2", list_rows=[_ROW_B])
        + _table("G3", list_rows=[_ROW_A])
    )
    with pytest.raises(ContractError, match="found 3"):
        Reader._to_frame(str_html)


def test_unrelated_table_is_ignored() -> None:
    """A table without the header tail on the page does not disturb the two real ones."""
    str_other = "<table><tr><th>A</th><th>B</th></tr><tr><td>1</td><td>2</td></tr></table>"
    str_html = str_other + _table("G1", list_rows=[_ROW_A]) + _table("G2", list_rows=[_ROW_B])
    int_one_row_from_each_real_table = 2
    assert len(Reader._to_frame(str_html)) == int_one_row_from_each_real_table


def test_wider_row_raises() -> None:
    """The parser pads a table to its widest row, so a stray cell breaks the header match."""
    str_html = _table("G1", list_rows=[_ROW_A]) + _table("G2", list_rows=[_ROW_B]).replace(
        "<td>x</td>", "<td>x</td><td>y</td>"
    )
    with pytest.raises(ContractError, match=r"row 1 of 'G2' is wider"):
        Reader._to_frame(str_html)


def test_short_row_raises_naming_the_row() -> None:
    """A row missing its stamp cell is named, not read as an empty stamp."""
    str_html = _table("G1", list_rows=[_ROW_A]) + _table("G2", list_rows=[_ROW_B]).replace(
        "<td>x</td><td>01/04/22 02:20</td>", "<td>x</td>"
    )
    with pytest.raises(ContractError, match=r"row 1 of 'G2' has a blank"):
        Reader._to_frame(str_html)


def test_blank_file_name_raises() -> None:
    """A blank ``ARQUIVOS_CLEARING_B3`` is a layout change, not a file."""
    with pytest.raises(ContractError, match=r"row 1 of 'G1' has a blank"):
        Reader._to_frame(
            _table("G1", list_rows=[("", "09/12/26 18:27")]) + _table("G2", list_rows=[_ROW_B])
        )


def test_header_with_four_th_cells_is_read() -> None:
    """A header written as four separate ``<th>`` still takes its group from the first cell."""
    str_head = "<th>G1</th><th>G1</th><th>Data</th><th>Atualização</th>"
    str_first = _table("G1", list_rows=[_ROW_A]).replace(
        '<th colspan="2">G1</th><th>Data</th><th>Atualização</th>', str_head
    )
    df_out = Reader._to_frame(str_first + _table("G2", list_rows=[_ROW_B]))
    assert df_out["INFERIDO_GRUPO"].tolist() == ["G1", "G2"]


def test_two_span_file_name_is_joined() -> None:
    """Portuguese and English spans of a name are joined by a space."""
    str_first = _table("G1", list_rows=[_ROW_A]).replace(
        f"<span>{_ROW_A[0]}</span>", "<span>Arquivo</span>\n <span>Index file</span>"
    )
    df_out = Reader._to_frame(str_first + _table("G2", list_rows=[_ROW_B]))
    assert df_out["ARQUIVOS_CLEARING_B3"].iloc[0] == "Arquivo Index file"


def test_empty_table_warns_naming_the_group(caplog: pytest.LogCaptureFixture) -> None:
    """A table without file rows is logged by group name."""
    with caplog.at_level(logging.WARNING):
        Reader._to_frame(_table("G1", list_rows=[]) + _table("G2", list_rows=[_ROW_B]))
    assert any("'G1'" in rec.getMessage() for rec in caplog.records)


def test_table_without_body_rows_is_allowed() -> None:
    """A matching table with no rows contributes none, the other is still read."""
    assert (
        len(Reader._to_frame(_table("G1", list_rows=[]) + _table("G2", list_rows=[_ROW_B]))) == 1
    )


def test_both_tables_empty_raises() -> None:
    """Two header-only tables are an empty page, not an empty dataset."""
    with pytest.raises(ContractError, match="no file rows"):
        Reader._to_frame(_table("G1", list_rows=[]) + _table("G2", list_rows=[]))


def test_bad_stamp_raises() -> None:
    """An ``Atualização`` that is not dd/mm/yy HH:MM is rejected."""
    with pytest.raises(ContractError, match="dd/mm/yy HH:MM"):
        Reader._to_frame(
            _table("G", list_rows=[("Arquivo", "2026-12-09")]) + _table("H", list_rows=[_ROW_A])
        )


_PAGE = _table("G", list_rows=[_ROW_A]) + _table("H", list_rows=[_ROW_B])


@pytest.fixture
def df_stamped(monkeypatch: pytest.MonkeyPatch) -> pd.DataFrame:
    """Read a two-table page.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam.

    Returns
    -------
    pd.DataFrame
        The frame.
    """
    serve(monkeypatch, fn_body=lambda _url: _PAGE.encode("utf-8"))
    return Reader().read()


def test_read_keeps_the_rows_of_both_tables(df_stamped: pd.DataFrame) -> None:
    """One row per table."""
    int_one_row_from_each_real_table = 2
    assert len(df_stamped) == int_one_row_from_each_real_table


def test_read_stamps_the_url(df_stamped: pd.DataFrame) -> None:
    """Provenance carries the page URL."""
    assert (df_stamped["url"] == SEARCH_BY_TRADING_SESSION_URL).all()


def test_read_stamps_the_content_hash(df_stamped: pd.DataFrame) -> None:
    """Provenance carries the hash of the page."""
    str_hash = hashlib.sha256(_PAGE.encode()).hexdigest()

    assert (df_stamped["content_hash"] == str_hash).all()


def test_read_stamps_provenance(df_stamped: pd.DataFrame) -> None:
    """``read`` downloads the page and appends the provenance columns."""
    assert {"ARQUIVOS_CLEARING_B3", "ATUALIZACAO", "updated_at"} <= set(df_stamped.columns)


def test_read_stamps_every_row_updated_at_has_a_value(df_stamped: pd.DataFrame) -> None:
    """No row lacks the collection time."""
    assert df_stamped["updated_at"].notna().all()


def test_the_retry_policy_reaches_the_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """The reader makes as many attempts as its policy says."""
    list_urls = fail_attempts(monkeypatch)
    cls_policy = RetryPolicy(int_max_attempts=5, float_base_wait_s=0.0)

    with contextlib.suppress(OSError):
        Reader(cls_retry_policy=cls_policy).read()

    assert len(list_urls) == cls_policy.int_max_attempts
