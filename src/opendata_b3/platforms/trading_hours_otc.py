"""Trading hours of the organised OTC market (balcão organizado).

Reads the table of B3's *Horário de negociação* > *Balcão organizado* page: one row (``Todos os
ativos``) with the start and end of each window — order cancellation, pre-opening, trading, the
option exercise windows, closing call, its cancellation and the after-market trading.

Usage::

    from opendata_b3.platforms import TradingHoursOtcReader

    df = TradingHoursOtcReader().read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.platforms.trading_hours_otc import TRADING_HOURS_OTC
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
        The ``MERCADO`` column.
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
        ("MERCADO", None),
        ("CANCELAMENTO_DE_OFERTAS_INICIO", "Cancelamento de ofertas / Início"),
        ("CANCELAMENTO_DE_OFERTAS_FIM", "Cancelamento de ofertas / Fim"),
        ("PRE_ABERTURA_INICIO", "Pré-abertura / Início"),
        ("PRE_ABERTURA_FIM", "Pré-abertura / Fim"),
        ("NEGOCIACAO_INICIO", "Negociação / Início"),
        ("NEGOCIACAO_FIM", "Negociação / Fim"),
        (
            "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_INICIO",
            f"{_BEFORE} / Início",
        ),
        (
            "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_FIM",
            f"{_BEFORE} / Fim",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ENCERRAMENTO_DE_POSICAO_INICIO",
            f"{_AT_CLOSING} / Início",
        ),
        ("EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ENCERRAMENTO_DE_POSICAO_FIM", f"{_AT_CLOSING} / Fim"),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_INICIO",
            f"{_AT_HOLDER} / Início",
        ),
        (
            "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_FIM",
            f"{_AT_HOLDER} / Fim",
        ),
        ("CALL_DE_FECHAMENTO_INICIO", "Call de fechamento / Início"),
        ("CALL_DE_FECHAMENTO_FIM", "Call de fechamento / Fim"),
        ("CANCELAMENTO_DE_OFERTAS_INICIO_2", "Cancelamento de Ofertas / Início"),
        ("CANCELAMENTO_DE_OFERTAS_FIM_2", "Cancelamento de Ofertas / Fim"),
        ("AFTER_MARKET_NEGOCIACAO_INICIO", "After-market / Negociação / Início"),
        ("AFTER_MARKET_NEGOCIACAO_FIM", "After-market / Negociação / Fim"),
    )
