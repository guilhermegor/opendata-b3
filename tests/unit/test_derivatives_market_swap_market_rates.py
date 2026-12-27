"""Unit tests for the swap market rates reader (``TS{yymmdd}.ex_``).

The rows are verbatim excerpts of a real ``TS261204`` (30,589 records): a plain positive rate, a
negative one, an accented description, and a rate of the ``Curva Zero Juro`` kind. The
self-extracting wrapper is rebuilt around them in the test.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest

from opendata_b3.search_trading_session import derivatives_market_swap_market_rates as module
from opendata_b3.search_trading_session.derivatives_market_swap_market_rates import (
    DerivativesMarketSwapMarketRatesReader,
)


_LINES = [
    "0000010010120261204T1021  LFT            0008700057+00000000716000M00087",
    "0001790010120261204T1ACC  DIxDOL Aj. Cupo0000300001-00001771580000F00001",
    "0113390010120261204T1IAS  IPCA SINTÉTICO 0000300001+00077065900000F00001",
    "0305890010120261204T1ZUS  Curva Zero Juro1230908440+00000068220000M12309",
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
        zip_inner.writestr("TaxaSwap.txt", "\r\n".join(_LINES).encode("latin-1"))
    buf_outer = io.BytesIO()
    with zipfile.ZipFile(buf_outer, "w", zipfile.ZIP_DEFLATED) as zip_outer:
        zip_outer.writestr("TS261204.ex_", b"MZ" + b"\x00" * 30 + buf_inner.getvalue())

    def _fake(str_url: str, *, path_dest: Path, int_timeout_s: int = 30) -> Path:
        path_dest.write_bytes(buf_outer.getvalue())
        return path_dest

    monkeypatch.setattr("opendata_b3._internal.utils.http_downloader.download_file", _fake)


def test_build_url_uses_two_digit_year_date() -> None:
    """The URL names ``TS`` + yymmdd + ``.ex_`` under the pregao download endpoint."""
    str_url = DerivativesMarketSwapMarketRatesReader(date(2026, 12, 4)).build_url()

    assert str_url.endswith("?filelist=TS261204.ex_")
    assert module.PREGAO_DOWNLOAD_BASE in str_url


@pytest.mark.usefixtures("_patch_download")
def test_read_types_every_column_and_keeps_sign_and_scale() -> None:
    """Rates are signed Decimals with 7 places; codes keep padding; the date is a date."""
    df_out = DerivativesMarketSwapMarketRatesReader(date(2026, 12, 4)).read()

    assert len(df_out) == len(_LINES)
    assert df_out["TAXA_TEORICA"].tolist() == [
        Decimal("0.0716000"),
        Decimal("-177.1580000"),
        Decimal("7706.5900000"),
        Decimal("6.8220000"),
    ]
    assert df_out["DATA_DE_GERACAO_DO_ARQUIVO"].iloc[0] == date(2026, 12, 4)
    assert df_out["DESCRICAO_DA_TAXA"].tolist()[2] == "IPCA SINTÉTICO"
    assert df_out["CODIGO_DO_VERTICE"].tolist()[1] == "00001"
    assert df_out["NUMERO_DE_DIAS_CORRIDOS_DA_TAXA_DE_JURO"].tolist() == [87, 3, 3, 12309]
    assert df_out["NUMERO_DE_SAQUES_DA_TAXA_DE_JURO"].tolist() == [57, 1, 1, 8440]
    assert not df_out[list(df_out.columns[:12])].isna().any().any()
