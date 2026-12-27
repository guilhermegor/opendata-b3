"""Unit tests for the theoretical-portfolio readers (IBOV, IBRA, IBXL).

Row shapes are copied from live ``GetPortfolioDay`` responses (2026-12-08): pt-BR numbers,
fixed-width ``type``, ``segment``/``partAcum`` always null.
"""

from __future__ import annotations

import base64
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3.market_data import (
    IbovTheoreticalPortfolioReader,
    IbraTheoreticalPortfolioReader,
    Ibrx50TheoreticalPortfolioReader,
)


_HEADER = {
    "date": "08/12/26",
    "text": "Quantidade Teórica Total",
    "part": "100,000",
    "partAcum": None,
    "textReductor": "Redutor",
    "reductor": "387.524.523,57429261",
    "theoricalQty": "107.227.765.143",
}


def _row(int_idx: int) -> dict[str, object]:
    return {
        "segment": None,
        "cod": f"AAAA{int_idx}",
        "asset": f"ASSET {int_idx}",
        "type": "ON      NM",
        "part": "0,567",
        "partAcum": None,
        "theoricalQty": "478.975.645",
    }


def _install(
    monkeypatch: pytest.MonkeyPatch, *, int_total: int, int_declared: int | None = None
) -> list[int]:
    """Serve ``int_total`` rows in pages of 120; return the list of requested pages."""
    list_requested: list[int] = []
    int_declared = int_total if int_declared is None else int_declared

    def _fake_download(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        dict_req = json.loads(base64.b64decode(str_url.rsplit("/", 1)[1]))
        int_page = dict_req["pageNumber"]
        list_requested.append(int_page)
        int_pages = -(-int_total // 120)
        list_all = [_row(idx) for idx in range(int_total)]
        path_dest.write_text(
            json.dumps(
                {
                    "page": {
                        "pageNumber": int_page,
                        "pageSize": 120,
                        "totalRecords": int_declared,
                        "totalPages": int_pages,
                    },
                    "header": _HEADER,
                    "results": list_all[(int_page - 1) * 120 : int_page * 120],
                }
            ),
            encoding="utf-8",
        )
        return path_dest

    monkeypatch.setattr(
        "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
    )
    return list_requested


def test_ibra_pages_until_declared_total_is_reached(monkeypatch: pytest.MonkeyPatch) -> None:
    """IBRA's 148 rows come from two pages, not the first one only."""
    list_requested = _install(monkeypatch, int_total=148)
    df_out = IbraTheoreticalPortfolioReader().read()
    assert list_requested == [1, 2]
    assert len(df_out) == 148
    assert df_out["INFERIDO_INDICE"].eq("IBRA").all()


def test_reader_types_weights_as_decimal_and_counts_as_int(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Weights are exact Decimal, counts Int64, the date a date."""
    _install(monkeypatch, int_total=76)
    df_out = IbovTheoreticalPortfolioReader().read()
    row = df_out.iloc[0]
    assert row["PART"] == Decimal("0.567")
    assert row["REDUCTOR"] == Decimal("387524523.57429261")
    assert row["THEORICAL_QTY"] == 478975645
    assert str(df_out["THEORICAL_QTY"].dtype) == "Int64"
    assert row["HEADER_THEORICAL_QTY"] == 107227765143
    assert row["DATE"] == date(2026, 12, 8)
    assert row["TYPE"] == "ON NM"
    assert df_out["PART_ACUM"].isna().all()


def test_reader_raises_when_rows_differ_from_declared_total(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A row count short of totalRecords is an error."""
    _install(monkeypatch, int_total=50, int_declared=148)
    with pytest.raises(ValueError, match="totalRecords=148"):
        Ibrx50TheoreticalPortfolioReader().read()


def test_raw_pages_of_two_indexes_are_kept_apart(
    monkeypatch: pytest.MonkeyPatch, *, tmp_path: Path
) -> None:
    """IBOV and IBRA in one directory keep their own pages."""
    _install(monkeypatch, int_total=3)
    for cls_reader in (IbovTheoreticalPortfolioReader, IbraTheoreticalPortfolioReader):
        cls_reader(path_raw=tmp_path).read()

    assert sorted(path.name for path in tmp_path.iterdir()) == [
        "theoretical_portfolio_ibov_page_0001.json",
        "theoretical_portfolio_ibra_page_0001.json",
    ]
