"""Data contract — trading hours of the organised OTC market (balcão organizado).

Page: *Horário de negociação* > *Balcão organizado*, under the PUMA trading system. The page's own
table is the contract, a four-level header flattened by the reader; its one row is ``Todos os
ativos``. Column names are the page's own pt-BR labels in UPPER_SNAKE. ``-`` cells become NA. A
**full-column** contract; ``INFERIDO_NOTAS_DE_RODAPE`` holds the footnote markers per cell.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


TRADING_HOURS_OTC = FileContract(
    "Trading hours — organised OTC",
    "trading_hours_otc",
    (
        "MERCADO",
        "CANCELAMENTO_DE_OFERTAS_INICIO",
        "CANCELAMENTO_DE_OFERTAS_FIM",
        "PRE_ABERTURA_INICIO",
        "PRE_ABERTURA_FIM",
        "NEGOCIACAO_INICIO",
        "NEGOCIACAO_FIM",
        "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_INICIO",
        "EXERCICIO_DE_OPCOES_ANTES_DO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_FIM",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ENCERRAMENTO_DE_POSICAO_INICIO",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_ENCERRAMENTO_DE_POSICAO_FIM",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_INICIO",
        "EXERCICIO_DE_OPCOES_NO_VENCIMENTO_EXERCICIO_DE_POSICAO_TITULAR_FIM",
        "CALL_DE_FECHAMENTO_INICIO",
        "CALL_DE_FECHAMENTO_FIM",
        "CANCELAMENTO_DE_OFERTAS_INICIO_2",
        "CANCELAMENTO_DE_OFERTAS_FIM_2",
        "AFTER_MARKET_NEGOCIACAO_INICIO",
        "AFTER_MARKET_NEGOCIACAO_FIM",
        "INFERIDO_NOTAS_DE_RODAPE",
    ),
    (),
    bool_full_column=True,
)
