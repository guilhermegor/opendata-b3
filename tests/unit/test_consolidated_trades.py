"""Unit tests for ``BdiConsolidatedTradesReader`` and its shared base.

The two-step token flow is exercised **offline**: ``download_file`` is patched at its own module
boundary and answers the request URL with the token JSON and the download URL with the CSV.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pandas as pd
import pytest

from opendata_b3.daily_bulletin import (
    BdiConsolidatedTradesAfterMktReader,
    BdiConsolidatedTradesReader,
)
from opendata_b3.daily_bulletin._base_consolidated_trades_reader import (
    _BaseConsolidatedTradesReader,
)


_HEADER = (
    "RptDt;TckrSymb;ISIN;SgmtNm;MinPric;MaxPric;TradAvrgPric;LastPric;OscnPctg;AdjstdQt;"
    "AdjstdQtTax;RefPric;TradQty;FinInstrmQty;NtlFinVol"
)
_ROWS = (
    "2026-12-07;BGIF27;BRBMEFBGI7Y7;AGRIBUSINESS;404;404,05;404,01;404;-0,19;404,8;;;7;10;1333233\n"
    "2026-12-07;BGIJ27;BRBMEFBGI849;AGRIBUSINESS;;;;;;404,05;;;;;\n"
)
_TOKEN = "abc+/=def"  # noqa: S105 - fixture value, not a credential
_REQUEST_JSON = (
    '{"redirectUrl":"~/download?token=' + _TOKEN + '","token":"' + _TOKEN + '","file":{}}'
)


def _csv(str_status: str = "Status do Arquivo: Final\n", *, str_body: str = _ROWS) -> bytes:
    return f"{str_status}{_HEADER}\n{str_body}".encode()


@pytest.fixture
def dict_state(monkeypatch: pytest.MonkeyPatch) -> dict[str, object]:
    """Patch the download seam; return its state.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Replaces ``download_file`` where the reader looks it up.

    Returns
    -------
    dict
        ``urls`` (requested, in order); ``bytes`` (the CSV served) a test may swap.
    """
    dict_out: dict[str, object] = {"urls": [], "bytes": _csv()}

    def _fake(str_url: str, *, path_dest: Path, **kwargs: object) -> Path:
        dict_out["urls"].append(str_url)  # type: ignore[attr-defined]
        path_dest.parent.mkdir(parents=True, exist_ok=True)
        if "requestname" in str_url:
            path_dest.write_text(_REQUEST_JSON, encoding="utf-8")
        else:
            path_dest.write_bytes(dict_out["bytes"])  # type: ignore[arg-type]
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)
    return dict_out


def test_read_requests_the_token_first(dict_state: dict[str, object]) -> None:
    """The reader requests the name and date, then downloads with the returned token."""
    BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert dict_state["urls"][0] == (
        "https://arquivos.b3.com.br/api/download/requestname"
        "?fileName=TradeInformationConsolidatedFile&date=2026-12-07&recaptchaToken="
    )


def test_read_downloads_with_the_quoted_token(dict_state: dict[str, object]) -> None:
    """The reader requests the name and date, then downloads with the returned token."""
    BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert (
        dict_state["urls"][1] == "https://arquivos.b3.com.br/api/download/?token=abc%2B%2F%3Ddef"
    )


def test_read_returns_the_report_date(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert df_out.loc[0, "RPT_DT"] == date(2026, 12, 7)


def test_read_keeps_the_maximum_price_exact(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert df_out.loc[0, "MAX_PRIC"] == Decimal("404.05")


def test_read_keeps_the_oscillation_exact(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert df_out.loc[0, "OSCN_PCTG"] == Decimal("-0.19")


def test_read_keeps_the_financial_volume_exact(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert df_out.loc[0, "NTL_FIN_VOL"] == Decimal("1333233")


def test_read_types_trad_qty_as_int64(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert str(df_out["TRAD_QTY"].dtype) == "Int64"


def test_read_returns_the_trade_quantity(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert df_out.loc[0, "TRAD_QTY"] == 7


def test_read_keeps_a_missing_trade_quantity(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert pd.isna(df_out.loc[1, "TRAD_QTY"])


def test_read_keeps_a_missing_minimum_price(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert pd.isna(df_out.loc[1, "MIN_PRIC"])


def test_read_keeps_the_adjusted_quote_exact(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert df_out.loc[1, "ADJSTD_QT"] == Decimal("404.05")


def test_read_stamps_a_content_hash(dict_state: dict[str, object]) -> None:
    """Dates, Decimals and Int64 come out typed; decimal commas become exact values."""
    df_out = BdiConsolidatedTradesReader(date(2026, 12, 7)).read()
    assert "content_hash" in df_out.columns


def test_a_final_file_status_is_surfaced(
    dict_state: dict[str, object], *, caplog: pytest.LogCaptureFixture
) -> None:
    """A Final status is kept on the reader and does not warn."""
    cls_reader = BdiConsolidatedTradesReader(date(2026, 12, 7))
    with caplog.at_level("WARNING"):
        cls_reader.read()
    assert cls_reader.str_file_status == "Final"


def test_a_final_file_logs_no_warning(
    dict_state: dict[str, object], *, caplog: pytest.LogCaptureFixture
) -> None:
    """A Final status is kept on the reader and does not warn."""
    cls_reader = BdiConsolidatedTradesReader(date(2026, 12, 7))
    with caplog.at_level("WARNING"):
        cls_reader.read()
    assert not caplog.records


def test_a_non_final_file_status_is_surfaced(
    dict_state: dict[str, object], *, caplog: pytest.LogCaptureFixture
) -> None:
    """A non-Final status is surfaced as a warning, not hidden."""
    dict_state["bytes"] = _csv("Status do Arquivo: Preliminar\n")
    cls_reader = BdiConsolidatedTradesReader(date(2026, 12, 7))
    with caplog.at_level("WARNING"):
        cls_reader.read()
    assert cls_reader.str_file_status == "Preliminar"


def test_a_non_final_file_logs_a_warning(
    dict_state: dict[str, object], *, caplog: pytest.LogCaptureFixture
) -> None:
    """A non-Final status is surfaced as a warning, not hidden."""
    dict_state["bytes"] = _csv("Status do Arquivo: Preliminar\n")
    cls_reader = BdiConsolidatedTradesReader(date(2026, 12, 7))
    with caplog.at_level("WARNING"):
        cls_reader.read()
    assert any("Preliminar" in str_msg for str_msg in caplog.messages)


def test_read_missing_status_line_raises(dict_state: dict[str, object]) -> None:
    """A file whose first line is the header (no status line) is rejected."""
    dict_state["bytes"] = _csv("")

    with pytest.raises(ValueError, match="Status do Arquivo"):
        BdiConsolidatedTradesReader(date(2026, 12, 7)).read()


def test_read_status_line_only_raises(dict_state: dict[str, object]) -> None:
    """A file holding only the status line (no header) fails loudly, not with an IndexError."""
    dict_state["bytes"] = b"Status do Arquivo: Final\n"

    with pytest.raises(ValueError, match="no header"):
        BdiConsolidatedTradesReader(date(2026, 12, 7)).read()


def test_read_ragged_row_raises(dict_state: dict[str, object]) -> None:
    """A row with the wrong number of fields is rejected, not shifted."""
    dict_state["bytes"] = _csv(str_body="2026-12-07;BGIF27;X\n")

    with pytest.raises(ValueError, match="expected 15 fields"):
        BdiConsolidatedTradesReader(date(2026, 12, 7)).read()


def test_the_token_response_is_kept_in_path_raw(
    dict_state: dict[str, object], *, tmp_path: Path
) -> None:
    """path_raw retains the request JSON and the untouched CSV (bronze layer)."""
    BdiConsolidatedTradesReader(date(2026, 12, 7), path_raw=tmp_path).read()
    assert (tmp_path / "bdi_consolidated_trades_2026-12-07_request.json").exists()


def test_the_downloaded_table_is_kept_as_sent(
    dict_state: dict[str, object], *, tmp_path: Path
) -> None:
    """path_raw retains the request JSON and the untouched CSV (bronze layer)."""
    BdiConsolidatedTradesReader(date(2026, 12, 7), path_raw=tmp_path).read()
    str_raw = (tmp_path / "TradeInformationConsolidatedFile_20261207.csv").read_text()
    assert str_raw.startswith("Status do Arquivo: Final")


def test_parse_token_falls_back_to_redirect_url(tmp_path: Path) -> None:
    """Without a ``token`` field, the token is taken from ``redirectUrl`` verbatim."""
    path_json = tmp_path / "r.json"
    path_json.write_text('{"redirectUrl":"~/download?token=a+b=="}', encoding="utf-8")

    assert _BaseConsolidatedTradesReader.parse_token(path_json) == "a+b=="


def test_parse_token_without_token_raises(tmp_path: Path) -> None:
    """An answer with no token (nothing published for the date) fails loudly."""
    path_json = tmp_path / "r.json"
    path_json.write_text("{}", encoding="utf-8")

    with pytest.raises(ValueError, match="no download token"):
        _BaseConsolidatedTradesReader.parse_token(path_json)


def test_subclass_missing_attributes_fails_at_definition() -> None:
    """A reader that forgets a required class attribute fails when the class is created."""
    with pytest.raises(NotImplementedError, match="str_file_name"):

        class _Incomplete(_BaseConsolidatedTradesReader):
            str_source_key = "x"


def test_token_responses_of_other_sessions_and_tables_are_kept_apart(
    dict_state: dict[str, object], *, tmp_path: Path
) -> None:
    """Two sessions and two files in one directory keep every request JSON and CSV."""
    for cls_reader, int_day in (
        (BdiConsolidatedTradesReader, 7),
        (BdiConsolidatedTradesReader, 7),
        (BdiConsolidatedTradesReader, 8),
        (BdiConsolidatedTradesAfterMktReader, 7),
    ):
        cls_reader(date(2026, 12, int_day), path_raw=tmp_path).read()
    assert sorted(path.name for path in tmp_path.glob("*.json")) == [
        "bdi_consolidated_trades_2026-12-07_request.json",
        "bdi_consolidated_trades_2026-12-08_request.json",
        "bdi_consolidated_trades_after_mkt_2026-12-07_request.json",
    ]


def test_downloads_of_other_sessions_and_tables_are_kept_apart(
    dict_state: dict[str, object], *, tmp_path: Path
) -> None:
    """Two sessions and two files in one directory keep every request JSON and CSV."""
    for cls_reader, int_day in (
        (BdiConsolidatedTradesReader, 7),
        (BdiConsolidatedTradesReader, 7),
        (BdiConsolidatedTradesReader, 8),
        (BdiConsolidatedTradesAfterMktReader, 7),
    ):
        cls_reader(date(2026, 12, int_day), path_raw=tmp_path).read()
    assert len([p for p in tmp_path.glob("*.csv") if "_table" not in p.name]) == 3
