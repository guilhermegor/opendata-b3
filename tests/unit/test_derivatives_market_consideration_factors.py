"""Unit tests for the consideration factors reader (``GL{yymmdd}.zip``).

The rows are verbatim excerpts of a real ``GL260205`` (7,285 records): a futures row, a call, a
put, and an 86-character stock-option row. The ZIP-in-ZIP wrapper is rebuilt around them.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
import logging
from pathlib import Path
import zipfile

import pytest

from opendata_b3._internal.utils.retry import LogEmitter
from opendata_b3.search_trading_session.derivatives_market_consideration_factors import (
    STR_SOURCE_DISCONTINUED_MESSAGE,
    DerivativesMarketConsiderationFactorsReader,
)


_LINES = [
    "20260206OC12F27 20270104OC1F27                N02000000000000000+0000000000008928600",
    "20260206DOL3NV8720260701DOLN26C005100       CEN02000000005100000+0000000000008055000",
    "20260206DOL3NVD720260701DOLN26P005100       VEN02000000005100000-0000000000001752000",
    "20260206MBRFO2H26 20260320MBRFOH26              N02000000000000000+0000000000010000000",
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, list_lines: list[str]) -> None:
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("GTSLine.txt", "\r\n".join(list_lines).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("GL260205.zip", buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_build_url_uses_two_digit_year_date() -> None:
    """The URL names ``GL`` + yymmdd + ``.zip``."""
    str_url = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).build_url()

    assert str_url.endswith("?filelist=GL260205.zip")


def test_build_url_without_date_raises() -> None:
    """A date is required."""
    with pytest.raises(ValueError, match="date_ref"):
        DerivativesMarketConsiderationFactorsReader().build_url()


def test_read_returns_every_fixture_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert len(df_out) == 4


def test_read_keeps_the_signed_weights_to_seven_places(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_FATOR_PONDERACAO"].tolist() == [
        Decimal("0.8928600"),
        Decimal("0.8055000"),
        Decimal("-0.1752000"),
        Decimal("1.0000000"),
    ]


def test_read_keeps_the_strike_to_three_places(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_PRECO_EXERCICIO"].tolist()[1] == Decimal("5100.000")


def test_read_returns_the_types(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_TIPO"].tolist() == ["N", "CEN", "VEN", "N"]


def test_read_aligns_the_fpr_code_of_the_narrow_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_CODIGO_FPR"].tolist()[3] == "MBRFO2H26"


def test_read_aligns_the_instrument_code_of_the_narrow_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_CODIGO_INSTRUMENTO"].tolist()[3] == "MBRFOH26"


def test_read_keeps_the_inferido_data_vencimento_value_of_row_3(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_DATA_VENCIMENTO"].iloc[3] == date(2026, 3, 20)


def test_read_keeps_the_inferido_data_base_value_of_row_0(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_DATA_BASE"].iloc[0] == date(2026, 2, 6)


def test_read_returns_field_48(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert df_out["INFERIDO_CAMPO_48"].tolist() == ["02"] * 4


def test_read_publishes_no_undocumented_column(monkeypatch: pytest.MonkeyPatch) -> None:
    """Signed Decimals with 7 places, strike with 3, and the 86-character row aligned."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
    assert not any(str_col.startswith("UNDOC") for str_col in df_out.columns)


def test_read_leaves_inferido_data_vencimento_all_null(monkeypatch: pytest.MonkeyPatch) -> None:
    """The ``00000000`` maturity of the 2017-2020 ``OZ1`` records reads as null."""
    _serve(
        monkeypatch,
        list_lines=[
            "20200604OZ15000500000000OZ10005               N02000000000000000+0000000000010000000"
        ],
    )
    df_out = DerivativesMarketConsiderationFactorsReader(date(2020, 6, 3)).read()
    assert df_out["INFERIDO_DATA_VENCIMENTO"].isna().all()


def test_read_keeps_the_inferido_codigo_fpr_value_of_row_0(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The ``00000000`` maturity of the 2017-2020 ``OZ1`` records reads as null."""
    _serve(
        monkeypatch,
        list_lines=[
            "20200604OZ15000500000000OZ10005               N02000000000000000+0000000000010000000"
        ],
    )
    df_out = DerivativesMarketConsiderationFactorsReader(date(2020, 6, 3)).read()
    assert df_out["INFERIDO_CODIGO_FPR"].iloc[0] == "OZ150005"


def test_read_warns_that_the_source_is_no_longer_updated(
    monkeypatch: pytest.MonkeyPatch, *, caplog: pytest.LogCaptureFixture
) -> None:
    """Every read logs a warning (the package's logger), not a print."""
    _serve(monkeypatch, list_lines=_LINES)

    with caplog.at_level(logging.WARNING):
        DerivativesMarketConsiderationFactorsReader(
            date(2026, 2, 5), cls_logger=LogEmitter(logging.getLogger("t"))
        ).read()

    assert any(
        rec.levelno == logging.WARNING and rec.getMessage() == STR_SOURCE_DISCONTINUED_MESSAGE
        for rec in caplog.records
    )


def test_read_unknown_width_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    """A record that is neither 84 nor 86 characters is rejected, not guessed."""
    _serve(monkeypatch, list_lines=[_LINES[0][:-1]])

    with pytest.raises(ValueError, match="chars"):
        DerivativesMarketConsiderationFactorsReader(date(2026, 2, 5)).read()
