"""Unit tests for the dollar swap mark-to-market reader (``MM{yymmdd}.ex_``).

The rows are verbatim records of real files (``MM081103``, ``MM200203``, ``MM261204``): a negative
and a positive market rate, a series with zero calendar days, and the 2008 records whose last field
(discount factor over the basic operating rate) is still populated. The self-extracting wrapper is
rebuilt around them in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pandas as pd
import pytest

from opendata_b3.search_trading_session import derivatives_market_dollar_swap as module
from opendata_b3.search_trading_session.derivatives_market_dollar_swap import (
    DerivativesMarketDollarSwapReader,
)


_LINES = [
    "0000010010120081103     0SCCZ801S2008120100028-000297999"
    "999097682222222222200000000005118638669600982834444444444",
    "0000010010120200203     0SCSG003S2020020300000+000000000"
    "000100000000000000000000000005000000000000000000000000000",
    "0000010010120261204     0SCSF704S2027010400031-000116810"
    "000098994136111111100000000005050804215700000000000000000",
    "0000040010120261204     0SCSJ701S2027040100118+000011210"
    "000100367438888888800000000004981695314090000000000000000",
]


@pytest.fixture
def _patch_download(monkeypatch: pytest.MonkeyPatch) -> None:
    """Serve the excerpt wrapped as B3 serves it: ZIP > MZ-stubbed ZIP > text.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        The patcher for the download seam.
    """
    buf_inner = io.BytesIO()
    with zipfile.ZipFile(buf_inner, "w") as zip_inner:
        zip_inner.writestr("Market.txt", "\r\n".join(_LINES).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("MM261204.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


@pytest.fixture
def df_out(_patch_download: object) -> pd.DataFrame:
    """Return the frame read from the served rows."""
    return DerivativesMarketDollarSwapReader(date(2026, 12, 4)).read()


def test_url_targets_the_endpoint_page() -> None:
    """The URL names ``MM`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    str_url = DerivativesMarketDollarSwapReader(date(2026, 12, 4)).build_url()
    assert str_url.endswith("?filelist=MM261204.ex_")


def test_url_uses_the_pregao_download_base() -> None:
    """The URL names ``MM`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    str_url = DerivativesMarketDollarSwapReader(date(2026, 12, 4)).build_url()
    assert module.PREGAO_DOWNLOAD_BASE in str_url


def test_build_url_without_date_raises() -> None:
    """A reader built without a date cannot name a file."""
    with pytest.raises(ValueError, match="date_ref"):
        DerivativesMarketDollarSwapReader().build_url()


def test_read_returns_every_line(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert len(df_out) == len(_LINES)


def test_read_drops_the_sign_column(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert "SINAL_DA_TAXA_DE_MERCADO" not in df_out.columns


def test_read_folds_the_sign_into_the_market_rate(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert df_out["TAXA_DE_MERCADO"].tolist() == [
        Decimal("-29.7999999"),
        Decimal("0"),
        Decimal("-11.6810000"),
        Decimal("1.1210000"),
    ]


def test_read_scales_the_discount_factor(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert df_out["FATOR_DE_DESCONTO"].tolist() == [
        Decimal("0.976822222222222"),
        Decimal("1.000000000000000"),
        Decimal("0.989941361111111"),
        Decimal("1.003674388888888"),
    ]


def test_read_scales_the_market_value(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert df_out["VALOR_DE_MERCADO"].tolist() == [
        Decimal("51186.3866960"),
        Decimal("50000.0000000"),
        Decimal("50508.0421570"),
        Decimal("49816.9531409"),
    ]


def test_read_scales_the_basic_rate_discount_factor(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert df_out["FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA"].tolist()[0] == Decimal(
        "0.982834444444444"
    )


def test_read_keeps_a_zero_basic_rate_discount_factor(df_out: pd.DataFrame) -> None:
    """The rate is a signed 7-place Decimal; factors have 15 places; the value 7 places."""
    assert df_out["FATOR_DE_DESCONTO_TAXA_OPERACIONAL_BASICA"].tolist()[3] == Decimal("0")


def test_read_keeps_leading_zeros_in_the_transaction_id(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["IDENTIFICACAO_DA_TRANSACAO"].tolist()[3] == "000004"


def test_read_keeps_the_complemento_da_transacao_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["COMPLEMENTO_DA_TRANSACAO"].iloc[0] == "001"


def test_read_keeps_the_tipo_de_registro_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["TIPO_DE_REGISTRO"].iloc[0] == "01"


def test_read_keeps_the_referencia_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["REFERENCIA"].iloc[0] == "0"


def test_read_returns_the_product_codes(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["CODIGO_DO_PRODUTO"].tolist() == ["SCC", "SCS", "SCS", "SCS"]


def test_read_returns_the_series(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["SERIE"].tolist() == ["Z801", "G003", "F704", "J701"]


def test_read_returns_the_adjustment_indicator(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["INDICADOR_DE_AJUSTE_PERIODICO"].unique().tolist() == ["S"]


def test_read_keeps_the_data_de_geracao_do_arquivo_value_of_row_0(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].iloc[0] == date(2008, 11, 3)


def test_read_parses_the_maturity_date(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["DATA_DE_VENCIMENTO"].tolist()[2] == date(2027, 1, 4)


def test_read_returns_the_calendar_days(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert df_out["PRAZO_EM_DIAS_CORRIDOS"].tolist() == [28, 0, 31, 118]


def test_read_leaves_no_leading_column_missing(df_out: pd.DataFrame) -> None:
    """Codes stay text with their padding, dates are dates, the term is an integer."""
    assert not df_out[list(df_out.columns[:14])].isna().any().any()
