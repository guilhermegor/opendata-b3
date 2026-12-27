"""Unit tests for the reader of the BDI table ``NegotiStrategi``.

The lifecycle is covered by ``test_base_bdi_reader``; here the reader's declarations and value
shapes are checked offline against verbatim rows of live responses (sessions named below).
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

import pytest

from opendata_b3._internal.config.contracts.daily_bulletin.stocks_traded_strategies import (  # noqa: E501
    BDI_STOCKS_TRADED_STRATEGIES,
)
from opendata_b3.daily_bulletin import BdiStocksTradedStrategiesReader


_COLUMNS = [
    "IdSer",
    "TckrSymb",
    "Specification",
    "Asset",
    "Market",
    "PExerc",
    "DueDate",
    "Maxi",
    "Mini",
    "Qtde",
    "NNeg",
    "FinancialVol",
    "Spread",
]
# Verbatim rows of the sessions 2026-11-27, 2026-12-01.
_RAW_ROWS = (
    '[[1,"UD:IDIGN850446","COMPRA","IDIJ27P567800","PUT",567800,"2027-04-01T00:00:00",18,18,500'
    "00,1,3548000,null,null],"
    '[2,"UD:IDIGN850446","VENDA","IDIJ27P567700","PUT",567700,"2027-04-01T00:00:00",18,18,50000'
    ",1,2648000,null,null],"
    '[165,"UD:PETRGN920100","COMPRA","PETRB48","CALL",48.44,"2027-02-19T00:00:00",-3.25,-3.25,5'
    "0000,1,82000,null,null],"
    '[135,"UD:PGMNGN940128","COMPRA","PGMNB270","CALL",2.7,"2027-02-19T00:00:00",0.22,0.22,1000'
    "00,1,33000,null,null]]"
)


@pytest.fixture
def serve(monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    """Serve one response body at the download seam.

    Parameters
    ----------
    monkeypatch : pytest.MonkeyPatch
        Fixture used to replace the download seam at its own module boundary.

    Returns
    -------
    Callable
        Installs the fake for the given raw rows and table text.
    """

    def _install(
        str_rows: str,
        *,
        str_text: str = (
            "Análise das diferentes abordagens de negociação utilizadas no mercado, incluindo"
            " estratégias de compra e venda, alocação de ativos e gerenciamento de risco."
        ),
    ) -> None:
        def _fake_download(
            str_url: str,
            *,
            path_dest: Path,
            int_timeout_s: int = 30,
            bytes_payload: bytes | None = None,
            str_content_type: str | None = None,
        ) -> Path:
            str_columns = json.dumps([{"name": str_name} for str_name in _COLUMNS])
            str_texts = json.dumps([{"textPt": str_text}])
            path_dest.parent.mkdir(parents=True, exist_ok=True)
            path_dest.write_text(
                f'{{"table": {{"columns": {str_columns}, "texts": {str_texts}, '
                f'"values": {str_rows}}}}}',
                encoding="utf-8",
            )
            return path_dest

        monkeypatch.setattr(
            "opendata_b3._internal.utils.http_downloader.download_file", _fake_download
        )

    return _install


def test_read_returns_the_contract_columns_typed(serve: Callable[..., None]) -> None:
    """Every source column arrives, in order, the due date as a ``date``."""
    serve(_RAW_ROWS)
    df_out = BdiStocksTradedStrategiesReader(date(2026, 12, 22)).read()

    assert list(df_out.columns[:13]) == list(BDI_STOCKS_TRADED_STRATEGIES.tuple_required)
    assert df_out["DUE_DATE"].iloc[0] == date.fromisoformat("2027-04-01")
    assert df_out["SPREAD"].isna().all()
    assert df_out["QTDE"].iloc[0] == 50000
    assert df_out["NNEG"].iloc[0] == 1


def test_one_strategy_has_a_buy_and_a_sell_row(serve: Callable[..., None]) -> None:
    """``TCKR_SYMB`` repeats; ``ID_SER`` tells the rows apart."""
    serve(_RAW_ROWS)
    df_out = BdiStocksTradedStrategiesReader(date(2026, 12, 22)).read()

    assert df_out["TCKR_SYMB"].iloc[0] == df_out["TCKR_SYMB"].iloc[1]
    assert set(df_out["SPECIFICATION"].iloc[:2]) == {"COMPRA", "VENDA"}


def test_prices_are_exact_decimals_and_can_be_negative(serve: Callable[..., None]) -> None:
    """A negative strategy price and a fractional strike keep the source's digits."""
    serve(_RAW_ROWS)
    df_out = BdiStocksTradedStrategiesReader(date(2026, 12, 22)).read()

    assert df_out["MAXI"].iloc[2] == Decimal("-3.25")
    assert df_out["PEXERC"].iloc[3] == Decimal("2.7")
    for str_col in ("PEXERC", "MAXI", "MINI", "FINANCIAL_VOL"):
        assert all(isinstance(cls_v, Decimal) for cls_v in df_out[str_col])
