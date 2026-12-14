"""Unit tests for the historical-sigma reader.

Row shapes are copied from the live ``GetListVolatilities`` response (2026-12-08): pt-BR
numbers, fixed-width ``serie``, an Ibovespa row with empty ``code``/``serie``.
"""

from __future__ import annotations

import base64
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3.market_files import HistoricalSigmaReader


def _row(int_idx: int) -> dict[str, object]:
    dict_row: dict[str, object] = {
        "code": f"AAAA{int_idx}",
        "tradingName": f"ASSET {int_idx}",
        "serie": "ON      NM",
    }
    for months in (1, 3, 6, 12):
        dict_row[f"standardDeviation{months}"] = "0,0174928556845"
        dict_row[f"annualizedVolatility{months}"] = "27,77"
    return dict_row


def _install(
    monkeypatch: pytest.MonkeyPatch, int_total: int, int_declared: int | None = None
) -> list[int]:
    """Serve ``int_total`` rows in pages of 120; return the requested pages."""
    list_requested: list[int] = []
    int_declared = int_total if int_declared is None else int_declared

    def _fake_download(str_url: str, path_dest: Path, *args: object, **kwargs: object) -> Path:
        dict_req = json.loads(base64.b64decode(str_url.rsplit("/", 1)[1]))
        int_page = dict_req["pageNumber"]
        list_requested.append(int_page)
        list_all = [_row(idx) for idx in range(int_total)]
        path_dest.write_text(
            json.dumps(
                {
                    "page": {
                        "pageNumber": int_page,
                        "pageSize": 120,
                        "totalRecords": int_declared,
                        "totalPages": -(-int_total // 120),
                    },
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


def test_pages_until_declared_total(monkeypatch: pytest.MonkeyPatch) -> None:
    """447 rows come from four pages, not the first one only."""
    list_requested = _install(monkeypatch, 447)
    df_out = HistoricalSigmaReader().read()
    assert list_requested == [1, 2, 3, 4]
    assert len(df_out) == 447


def test_values_are_exact_decimals_and_serie_is_trimmed(monkeypatch: pytest.MonkeyPatch) -> None:
    """pt-BR text becomes ``Decimal`` (scale kept) and padding collapses."""
    _install(monkeypatch, 3)
    df_out = HistoricalSigmaReader().read()
    assert df_out["STANDARD_DEVIATION1"].iloc[0] == Decimal("0.0174928556845")
    assert df_out["ANNUALIZED_VOLATILITY12"].iloc[0] == Decimal("27.77")
    assert df_out["SERIE"].iloc[0] == "ON NM"
    assert {"CODE", "TRADING_NAME", "STANDARD_DEVIATION6"} <= set(df_out.columns)


def test_declared_total_mismatch_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A short read cannot pass as a complete snapshot."""
    _install(monkeypatch, 5, int_declared=9)
    with pytest.raises(ValueError, match="totalRecords"):
        HistoricalSigmaReader().read()


def test_unknown_key_raises() -> None:
    """Drift in the payload fails loudly."""
    with pytest.raises(ValueError, match="unknown row key"):
        HistoricalSigmaReader._to_frame([{**_row(0), "novo": "x"}])
