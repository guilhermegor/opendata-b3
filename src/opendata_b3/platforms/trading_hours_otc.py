"""Trading hours of the organised OTC market (balcão organizado).

Reads the table of B3's *Horário de negociação* > *Balcão organizado* page: one row (``Todos os
ativos``) with the start and end of each window — order cancellation, pre-opening, trading, the
option exercise windows, closing call, its cancellation and the after-market trading.

Usage::

    from opendata_b3.platforms import TradingHoursOtcReader

    df = TradingHoursOtcReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts import TRADING_HOURS_OTC
from opendata_b3.platforms._base_trading_hours_reader import _BaseTradingHoursReader


_BASE = (
    "https://www.b3.com.br/pt_br/solucoes/plataformas/puma-trading-system/"
    "para-participantes-e-traders/horario-de-negociacao/"
)
_BEFORE = "Exercício de opções / Antes do vencimento / Exercício de posição titular"
_AT_CLOSING = "Exercício de opções / No vencimento / Encerramento de posição"
_AT_HOLDER = "Exercício de opções / No vencimento / Exercício de posição titular"


class TradingHoursOtcReader(_BaseTradingHoursReader):
    """Reader for the organised-OTC trading-hours table.

    The page writes ``Cancelamento de ofertas`` in two cases, which is why the header check
    compares those two columns case-sensitively: the second one (after the closing call) is the
    cancellation of the closing call. The first column's label is B3's wording of the market and
    is not checked.

    Attributes
    ----------
    str_source_key : str
        Provenance source key.
    str_url : str
        The *Balcão organizado* page.
    int_table : int
        The page's only table.
    int_header_rows : int
        Four header rows.
    int_key_cols : int
        The ``market`` column.
    cls_contract : FileContract
        The columns a consumer may rely on.
    list_columns : tuple of tuple
        Column names and the page header each one must sit under.
    """

    str_source_key = "trading_hours_otc"
    str_url = f"{_BASE}balcao-organizado/"
    int_table = 0
    int_header_rows = 4
    int_key_cols = 1
    cls_contract = TRADING_HOURS_OTC
    list_columns = (  # noqa: RUF012 - declarative class-level config
        ("market", None),
        ("order_cancellation_start", "Cancelamento de ofertas / Início"),
        ("order_cancellation_end", "Cancelamento de ofertas / Fim"),
        ("pre_opening_start", "Pré-abertura / Início"),
        ("pre_opening_end", "Pré-abertura / Fim"),
        ("trading_start", "Negociação / Início"),
        ("trading_end", "Negociação / Fim"),
        ("exercise_before_expiry_holder_start", f"{_BEFORE} / Início"),
        ("exercise_before_expiry_holder_end", f"{_BEFORE} / Fim"),
        ("exercise_at_expiry_position_closing_start", f"{_AT_CLOSING} / Início"),
        ("exercise_at_expiry_position_closing_end", f"{_AT_CLOSING} / Fim"),
        ("exercise_at_expiry_holder_start", f"{_AT_HOLDER} / Início"),
        ("exercise_at_expiry_holder_end", f"{_AT_HOLDER} / Fim"),
        ("closing_call_start", "Call de fechamento / Início"),
        ("closing_call_end", "Call de fechamento / Fim"),
        ("closing_call_cancellation_start", "Cancelamento de Ofertas / Início"),
        ("closing_call_cancellation_end", "Cancelamento de Ofertas / Fim"),
        ("after_market_trading_start", "After-market / Negociação / Início"),
        ("after_market_trading_end", "After-market / Negociação / Fim"),
    )
