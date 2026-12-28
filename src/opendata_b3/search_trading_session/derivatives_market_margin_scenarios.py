"""Pesquisa por Pregão margin scenarios for liquid assets (``CN{yymmdd}.zip``).

Each body record gives one primitive risk factor's value under one scenario and vertex. The
download is a ZIP holding a ZIP holding the headerless ``CENLIQWEB.txt``; the lifecycle lives in
``_base_pregao_text_reader._BasePregaoTextReader``. Two things differ from the other text files:
the header record has three fields (``01;aaaammdd;CENLIQWEB.TXT``), and every amount is a signed
17-digit integer whose last four digits are decimals (layout 17.4), rescaled here as text so the
read stays exact.

Layout document: ``CenariosdeMargemparaAtivosLiquidos-Atualizado.xlsx``. The same table is served
by the BDI ``MarginScenarios`` dataset (verified equal row for row, 2026-12-07); this file is one
download instead of 137 requests.
"""

from __future__ import annotations

from decimal import Decimal

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_margin_scenarios import (  # noqa: E501
    DERIVATIVES_MARKET_MARGIN_SCENARIOS,
)
from opendata_b3._internal.utils.typing import type_checker
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE
from opendata_b3.search_trading_session._base_pregao_text_reader import _BasePregaoTextReader


_AMOUNT_INDEXES: tuple[int, ...] = (4, 5, 6, 7)
_AMOUNT_DECIMALS: int = 4


@type_checker
def _scale_amounts(list_fields: list[str]) -> None:
    """Write the implied-decimal amounts with their point, in place.

    ``int()`` comes first, so a malformed amount fails here and not downstream.

    Parameters
    ----------
    list_fields : list of str
        A body record.
    """
    for int_idx in _AMOUNT_INDEXES:
        dec_val = Decimal(int(list_fields[int_idx])).scaleb(-_AMOUNT_DECIMALS)
        list_fields[int_idx] = f"{dec_val:.{_AMOUNT_DECIMALS}f}"


class DerivativesMarketMarginScenariosReader(_BasePregaoTextReader):
    """Reader for B3's margin scenarios for liquid assets file.

    ``VALOR`` and the three always-zero amount columns are exact ``Decimal`` (four places);
    ``VERTICE_CODIGO_DA_DISTRIBUICAO`` and ``ID_DO_CENARIO`` are ``Int64``; the factor name is
    stripped of its padding.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip``; ``None`` uses a temporary
        directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download.
    """

    str_source_key = "derivatives_market_margin_scenarios"
    cls_contract = DERIVATIVES_MARKET_MARGIN_SCENARIOS
    str_member = "CENLIQWEB.txt"
    int_header_fields = 3
    str_header_date_format = "%Y%m%d"
    list_columns = (
        "TIPO_DE_REGISTRO",
        "NOME_DO_FPR",
        "VERTICE_CODIGO_DA_DISTRIBUICAO",
        "ID_DO_CENARIO",
        "VALOR",
        "FATOR_CENARIO_OPCAO_COM_AJUSTE",
        "CHOQUE_CENARIO_MAIS_OPCAO_COM_AJUSTE",
        "CHOQUE_CENARIO_MENOS_OPCAO_COM_AJUSTE",
        "TIPO_DE_CHOQUE",
    )
    dict_dtypes = {
        "TIPO_DE_REGISTRO": "string",
        "NOME_DO_FPR": "string",
        "VERTICE_CODIGO_DA_DISTRIBUICAO": "Int64",
        "ID_DO_CENARIO": "Int64",
        "TIPO_DE_CHOQUE": "string",
    }
    list_date_cols = ("DATA",)
    list_decimal_cols = (
        "VALOR",
        "FATOR_CENARIO_OPCAO_COM_AJUSTE",
        "CHOQUE_CENARIO_MAIS_OPCAO_COM_AJUSTE",
        "CHOQUE_CENARIO_MENOS_OPCAO_COM_AJUSTE",
    )

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=CN{yymmdd}.zip``.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=CN{self.date_ref:%y%m%d}.zip"

    def _to_csv(self, str_text: str) -> str:
        """Strip the factor name and rescale the amounts, then render the headered CSV.

        Parameters
        ----------
        str_text : str
            The decoded ``.txt``.

        Returns
        -------
        str
            The base's CSV, with each amount as a four-place decimal string.

        Raises
        ------
        ValueError
            If an amount is not a signed integer, besides the base's own checks.
        """
        list_out = [self._fix_line(str_line) for str_line in str_text.split("\n")]
        return super()._to_csv("\n".join(list_out))

    def _fix_line(self, str_line: str) -> str:
        """Scale the amounts of a body record and leave any other line for the base to judge.

        Parameters
        ----------
        str_line : str
            One line.

        Returns
        -------
        str
            The line.
        """
        sep = self.str_csv_sep
        list_fields = str_line.removesuffix("\r").split(sep)
        if list_fields[0] == self.str_body_type and len(list_fields) == len(self.list_columns):
            list_fields[1] = list_fields[1].strip()
            _scale_amounts(list_fields)
        return sep.join(list_fields)
