"""Unit tests for the *Pesquisa por pregão* update time series reader.

The page shape is copied from the live page (2026-12-09): two tables, header ``<group> / <group> /
Data / Atualização``, ``dd/mm/yy HH:MM`` refresh stamps.
"""

from __future__ import annotations

import datetime
from pathlib import Path

import pytest

from opendata_b3._internal.utils.tabular_reader import ContractError
from opendata_b3.market_files import UpdatesSearchByTradingSessionUpdateTimeSeriesReader as Reader


def _table(
    str_group: str, list_rows: list[tuple[str, str]], str_tail: str = "Data|Atualização"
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


def test_reads_both_tables_with_datetimes() -> None:
    """Both tables are read; the group comes from the header, the stamp is a datetime."""
    str_html = _table("Arquivos - Clearing B3", [_ROW_A]) + _table("Cenários de risco", [_ROW_B])
    df_out = Reader._to_frame(str_html)
    assert list(df_out.columns) == ["INFERIDO_GRUPO", "ARQUIVOS_CLEARING_B3", "DATA_ATUALIZACAO"]
    assert df_out["INFERIDO_GRUPO"].tolist() == ["Arquivos - Clearing B3", "Cenários de risco"]
    assert df_out["DATA_ATUALIZACAO"].iloc[0] == datetime.datetime(2026, 12, 9, 18, 27)
    assert df_out["DATA_ATUALIZACAO"].iloc[1] == datetime.datetime(2022, 4, 1, 2, 20)


def test_header_drift_raises() -> None:
    """A renamed header fails loudly instead of reading the wrong cells."""
    with pytest.raises(ContractError, match="expected 2 tables"):
        Reader._to_frame(_table("G", [_ROW_A], "Data|Última"))


def test_one_drifted_table_raises() -> None:
    """A single reshaped table fails the read instead of silently vanishing."""
    str_html = _table("G1", [_ROW_A]) + _table("G2", [_ROW_B], "Data|Última")
    with pytest.raises(ContractError, match="found 1"):
        Reader._to_frame(str_html)


def test_extra_table_raises() -> None:
    """A third matching table is not absorbed as file rows."""
    str_html = _table("G1", [_ROW_A]) + _table("G2", [_ROW_B]) + _table("G3", [_ROW_A])
    with pytest.raises(ContractError, match="found 3"):
        Reader._to_frame(str_html)


def test_bad_stamp_raises() -> None:
    """An ``Atualização`` that is not dd/mm/yy HH:MM is rejected."""
    with pytest.raises(ContractError, match="dd/mm/yy HH:MM"):
        Reader._to_frame(_table("G", [("Arquivo", "2026-12-09")]) + _table("H", [_ROW_A]))


def test_read_stamps_provenance(monkeypatch: pytest.MonkeyPatch) -> None:
    """``read`` downloads the page and appends the provenance columns."""

    def _fake_download(str_url: str, path_dest: Path, *args: object, **kwargs: object) -> Path:
        path_dest.write_text(_table("G", [_ROW_A]) + _table("H", [_ROW_B]), encoding="utf-8")
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    df_out = Reader().read()
    assert len(df_out) == 2
    assert {"ARQUIVOS_CLEARING_B3", "DATA_ATUALIZACAO", "updated_at"} <= set(df_out.columns)
