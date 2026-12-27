"""Unit tests for the derivatives option reference premium reader (``RE{yymmdd}.ex_``).

The rows are verbatim lines of a real ``RE261204`` (7,918 records): a 2-decimal stock option, a
3-decimal commodity option and an index option. The self-extracting wrapper is rebuilt in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3.search_trading_session import (
    derivatives_market_option_reference_premium as module,
)
from opendata_b3.search_trading_session.derivatives_market_option_reference_premium import (
    DerivativesMarketOptionReferencePremiumReader,
)


_LINES = [
    "0000010010120261204BBC3ZV90CE202612040000000056000000000000000000002",
    "0030010010120261204DOL3F0GHVE203001020000000098500000000000020217593",
    "0060010010120261204IDI3JWGTVE202704010000000950000000000000366917553",
]


def _serve(monkeypatch: pytest.MonkeyPatch, *, list_lines: list[str]) -> None:
    """Serve ``list_lines`` wrapped as B3 serves it: ZIP > MZ-stubbed ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    list_lines : list of str
        The text member's lines.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("Premio.txt", "\r\n".join(list_lines).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("RE261204.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_url_targets_the_endpoint_page() -> None:
    """The URL names ``RE`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    str_url = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).build_url()
    assert str_url.endswith("?filelist=RE261204.ex_")


def test_url_uses_the_pregao_download_base() -> None:
    """The URL names ``RE`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    str_url = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).build_url()
    assert module.PREGAO_DOWNLOAD_BASE in str_url


def test_read_returns_every_fixture_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert len(df_out) == 3


def test_read_returns_the_commodity_codes(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["CODIGO_DA_MERCADORIA"].tolist() == ["BBC", "DOL", "IDI"]


def test_read_keeps_leading_zeros_in_the_transaction_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["IDENTIFICACAO_DA_TRANSACAO"].tolist()[1] == "003001"


def test_read_returns_the_option_series(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["SERIE_OPCOES"].tolist()[0] == "ZV90"


def test_read_returns_the_option_side(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["INDICADOR_DE_TIPO_DE_OPCAO"].tolist() == ["C", "V", "V"]


def test_read_returns_the_option_style(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["TIPO_DE_OPCAO"].tolist() == ["E", "E", "E"]


def test_read_stamps_the_reference_date_on_every_row(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["DATA_DE_REFERENCIA"].tolist() == [date(2026, 12, 4)] * 3


def test_read_keeps_the_data_de_vencimento_do_contrato_value_of_row_1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["DATA_DE_VENCIMENTO_DO_CONTRATO"].iloc[1] == date(2030, 1, 2)


def test_read_returns_the_number_of_decimals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["NUMERO_DE_CASAS_DECIMAIS"].tolist() == [2, 3, 3]


def test_read_scales_each_strike_by_its_decimals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["PRECO_DE_EXERCICIO_OPCOES"].tolist() == [
        Decimal("56000.00"),
        Decimal("9850.000"),
        Decimal("95000.000"),
    ]


def test_read_scales_each_premium_by_its_decimals(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert df_out["PRECO_DE_REFERENCIA_DA_OPCAO"].tolist() == [
        Decimal("0.00"),
        Decimal("2021.759"),
        Decimal("36691.755"),
    ]


def test_read_leaves_no_value_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prices use each record's own decimal places, as exact Decimals; dates are dates."""
    _serve(monkeypatch, list_lines=_LINES)
    df_out = DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
    assert not df_out.isna().any().any()


def test_read_rejects_a_line_of_the_wrong_width(monkeypatch: pytest.MonkeyPatch) -> None:
    """A record that is not 68 characters fails loudly instead of shifting columns."""
    _serve(monkeypatch, list_lines=[_LINES[0][:-1]])

    with pytest.raises(ValueError, match="line 1: 67 chars"):
        DerivativesMarketOptionReferencePremiumReader(date(2026, 12, 4)).read()
