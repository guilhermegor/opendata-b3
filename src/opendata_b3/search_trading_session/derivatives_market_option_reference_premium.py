"""B3 derivatives market — option reference premium (``RE{yymmdd}.ex_``).

One record per derivatives option, fixed-width (68 characters), laid out as in B3's ``Premio.xls``
document (``PS/PR/D105/0199``), with its Portuguese labels as column names. Prices carry the
record's own ``NUMERO_DE_CASAS_DECIMAIS`` (2 or 3 on ``RE261204``) as implied decimals and arrive
as exact :class:`~decimal.Decimal`. The equities counterpart is ``PE{yymmdd}.ex_``
(:class:`EquitiesOptionReferencePremiumsReader`).
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_option_reference_premium import (  # noqa: E501
    DERIVATIVES_MARKET_OPTION_REFERENCE_PREMIUM,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


class DerivativesMarketOptionReferencePremiumReader(_BasePregaoFixedWidthReader):
    """Reader for the derivatives option reference premium file of a trading session."""

    str_source_key = "derivatives_market_option_reference_premium"
    cls_contract = DERIVATIVES_MARKET_OPTION_REFERENCE_PREMIUM
    # (column, start, end), 1-based inclusive, straight from the layout document.
    tuple_fields = (
        ("IDENTIFICACAO_DA_TRANSACAO", 1, 6),
        ("COMPLEMENTO_DA_TRANSACAO", 7, 9),
        ("TIPO_DE_REGISTRO", 10, 11),
        ("DATA_DE_REFERENCIA", 12, 19),
        ("CODIGO_DA_MERCADORIA", 20, 22),
        ("TIPO_DE_MERCADO", 23, 23),
        ("SERIE_OPCOES", 24, 27),
        ("INDICADOR_DE_TIPO_DE_OPCAO", 28, 28),
        ("TIPO_DE_OPCAO", 29, 29),
        ("DATA_DE_VENCIMENTO_DO_CONTRATO", 30, 37),
        ("PRECO_DE_EXERCICIO_OPCOES", 38, 52),
        ("PRECO_DE_REFERENCIA_DA_OPCAO", 53, 67),
        ("NUMERO_DE_CASAS_DECIMAIS", 68, 68),
    )
    dict_implied_decimals = {
        "PRECO_DE_EXERCICIO_OPCOES": "NUMERO_DE_CASAS_DECIMAIS",
        "PRECO_DE_REFERENCIA_DA_OPCAO": "NUMERO_DE_CASAS_DECIMAIS",
    }
    dict_dtypes = {
        "IDENTIFICACAO_DA_TRANSACAO": "string",
        "COMPLEMENTO_DA_TRANSACAO": "string",
        "TIPO_DE_REGISTRO": "string",
        "CODIGO_DA_MERCADORIA": "string",
        "TIPO_DE_MERCADO": "string",
        "SERIE_OPCOES": "string",
        "INDICADOR_DE_TIPO_DE_OPCAO": "string",
        "TIPO_DE_OPCAO": "string",
        "NUMERO_DE_CASAS_DECIMAIS": "Int64",
    }
    list_date_cols = ("DATA_DE_REFERENCIA", "DATA_DE_VENCIMENTO_DO_CONTRATO")
    list_decimal_cols = ("PRECO_DE_EXERCICIO_OPCOES", "PRECO_DE_REFERENCIA_DA_OPCAO")

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=RE{yymmdd}.ex_``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=RE{self.date_ref:%y%m%d}.ex_"
