"""B3 derivatives market — consideration factors (``GL{yymmdd}.zip`` -> ``GTSLine.txt``).

.. warning::
   B3 **stopped updating this file**: the last session with content is 05/02/2026 and every
   later download is an empty ZIP (22 bytes). Before 02/2017 it is empty too. :meth:`read` logs a
   warning on every call and raises on an empty download, until B3 publishes it again.

One record per risk factor and instrument, fixed width, no separator, no header, Latin-1. B3
publishes **no layout** for it: the document on the download page (``RILPrecOpcoesAjuste.xls``,
valid 23/09/2008 to 24/05/2009) describes a different, ``;``-separated file and matches no record
(see the docs page). So the data defines the contract and **every column is inferred**
(``INFERIDO_`` prefix). Evidence, on real files of 2017-2026:

- ``INFERIDO_DATA_BASE`` (1-8): one date per file, the day after the session (``GL260205`` holds
  ``20260206``).
- ``INFERIDO_CODIGO_FPR`` (9-16): a risk-factor code (``DDI2F27``, ``DOL3NVD7``). It is 10 wide
  instead of 8 on the 86-character records (stock options, 9-character code), which shifts every
  later field by 2: the layout is chosen per line width.
- ``INFERIDO_DATA_VENCIMENTO``: never before the base date; ``00000000`` (null) on the 11
  ``OZ1`` records of 2017-2020 (no maturity); matches the maturity letter and year
  in the instrument code (``20270104`` and ``DDIF27``).
- ``INFERIDO_CODIGO_INSTRUMENTO`` (25-44): the instrument; option series end in ``C``/``P`` plus
  the strike digits (``DOLN26P005100``).
- ``INFERIDO_TIPO`` (45-47): ``CEN``/``CAN`` on call series (``C``), ``VEN``/``VAN`` on put
  series (``P``), ``N`` on non-options. Reading ``C``/``V`` = compra/venda and ``E``/``A`` =
  europeia/americana is a guess.
- ``INFERIDO_CAMPO_48`` (48-49): ``01``/``02``, no guess.
- ``INFERIDO_PRECO_EXERCICIO`` (50-64): 15 digits, zero on non-options; equals the strike digits
  of the series times 1000 (``005100`` -> ``000000005100000``). The 3 decimals are the choice
  that reproduces them; the unit is not given.
- ``INFERIDO_FATOR_PONDERACAO`` (65-84): sign + 19 digits, 7 decimals; the title B3 gives the
  file is "fatores de ponderação". Calls are positive, puts negative and, for the same strike,
  call minus put is about 1 (``DOLN26`` 5100: 0.8055 and -0.1752), like an option delta; futures
  and forwards are 1.0 or a discount factor (``OC12F27`` 0.89286).

``_TUPLE_FIELDS_86``: The code field is 10 wide on the 86-character records: everything after it
moves by 2.
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.search_trading_session.derivatives_market_consideration_factors import (  # noqa: E501
    DERIVATIVES_MARKET_CONSIDERATION_FACTORS,
)
from opendata_b3.search_trading_session._base_pregao_fixed_width_reader import (
    _BasePregaoFixedWidthReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


STR_SOURCE_DISCONTINUED_MESSAGE: str = (
    "B3 no longer updates the GL consideration factors file (last session with data: "
    "2026-02-05); this reader returns data only for sessions up to that date."
)

_TUPLE_FIELDS_84 = (
    ("INFERIDO_DATA_BASE", 1, 8),
    ("INFERIDO_CODIGO_FPR", 9, 16),
    ("INFERIDO_DATA_VENCIMENTO", 17, 24),
    ("INFERIDO_CODIGO_INSTRUMENTO", 25, 44),
    ("INFERIDO_TIPO", 45, 47),
    ("INFERIDO_CAMPO_48", 48, 49),
    ("INFERIDO_PRECO_EXERCICIO", 50, 64),
    ("INFERIDO_SINAL", 65, 65),
    ("INFERIDO_FATOR_PONDERACAO", 66, 84),
)
_TUPLE_FIELDS_86 = (
    ("INFERIDO_DATA_BASE", 1, 8),
    ("INFERIDO_CODIGO_FPR", 9, 18),
    ("INFERIDO_DATA_VENCIMENTO", 19, 26),
    ("INFERIDO_CODIGO_INSTRUMENTO", 27, 46),
    ("INFERIDO_TIPO", 47, 49),
    ("INFERIDO_CAMPO_48", 50, 51),
    ("INFERIDO_PRECO_EXERCICIO", 52, 66),
    ("INFERIDO_SINAL", 67, 67),
    ("INFERIDO_FATOR_PONDERACAO", 68, 86),
)


class DerivativesMarketConsiderationFactorsReader(_BasePregaoFixedWidthReader):
    """Reader for the consideration factors file of a trading session (discontinued by B3)."""

    str_source_key = "derivatives_market_consideration_factors"
    cls_contract = DERIVATIVES_MARKET_CONSIDERATION_FACTORS
    tuple_fields = _TUPLE_FIELDS_84
    dict_fields_by_width = {84: _TUPLE_FIELDS_84, 86: _TUPLE_FIELDS_86}  # noqa: RUF012
    dict_implied_decimals = {"INFERIDO_PRECO_EXERCICIO": 3, "INFERIDO_FATOR_PONDERACAO": 7}  # noqa: RUF012
    dict_signs = {"INFERIDO_FATOR_PONDERACAO": "INFERIDO_SINAL"}  # noqa: RUF012
    dict_dtypes = {  # noqa: RUF012
        "INFERIDO_CODIGO_FPR": "string",
        "INFERIDO_CODIGO_INSTRUMENTO": "string",
        "INFERIDO_TIPO": "string",
        "INFERIDO_CAMPO_48": "string",
    }
    tuple_zero_as_null = ("INFERIDO_DATA_VENCIMENTO",)
    list_date_cols = ("INFERIDO_DATA_BASE", "INFERIDO_DATA_VENCIMENTO")
    list_decimal_cols = ("INFERIDO_PRECO_EXERCICIO", "INFERIDO_FATOR_PONDERACAO")

    def build_url(self) -> str:
        """Return the download URL for :attr:`date_ref`.

        Returns
        -------
        str
            ``…/download?filelist=GL{yymmdd}.zip``.

        Raises
        ------
        ValueError
            If no ``date_ref`` was given.
        """
        if self.date_ref is None:
            raise ValueError("date_ref is required")
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=GL{self.date_ref:%y%m%d}.zip"

    def read(self) -> pd.DataFrame:
        """Warn that B3 no longer updates the source, then fetch and read it.

        Returns
        -------
        pd.DataFrame
            The typed, contract-validated, provenance-stamped rows.
        """
        self._cls_logger.log_message(STR_SOURCE_DISCONTINUED_MESSAGE, str_level="warning")
        return super().read()
