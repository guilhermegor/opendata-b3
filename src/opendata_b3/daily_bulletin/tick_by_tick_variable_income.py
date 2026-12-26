"""BDI trade by trade — every trade of a session in variable income (shares and their options).

The BDI's *Negócio a negócio* page. Its table ``TickByTickVariableIncome`` answers HTTP 500, so
the source is the file with ``type=2`` of ``drp.b3.com.br/rapinegocios/tickercsv/``; see
:mod:`opendata_b3.daily_bulletin._base_tick_by_tick_reader` for the download and the checks.

Columns follow B3's glossary *Negócio a negócio - Listados* (15/05/2023) and the live file, which
adds ``TIPO_DO_CANAL``. ``PRECO_NEGOCIO`` is :class:`~decimal.Decimal`. ``QUANTIDADE_NEGOCIADA``
is nullable ``Int64`` and is the quantity of the trade (the glossary calls it the number of trades
of the day, but each row is one trade). ``DATA_REFERENCIA`` and ``DATA_NEGOCIO`` are ``date`` and
can differ. Every code is text, and ``HORA_FECHAMENTO`` stays the nine digits ``HHMMSSNNN``
(UTC-3). A cancelled trade comes as a row with ``ACAO_ATUALIZACAO`` ``2``; no row is removed.

**B3's file can be incomplete.** For 2026-12-23 it holds 3,759 trades, all from 16:31 on, while
the bulletin counts 3,179,347 trades in that session. The file declares no count, so the reader
returns what B3 sends.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiTickByTickVariableIncomeReader

    for df in BdiTickByTickVariableIncomeReader(date(2026, 12, 22)).iter_trades():
        ...
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.tick_by_tick_variable_income import (
    BDI_TICK_BY_TICK_VARIABLE_INCOME,
)
from opendata_b3.daily_bulletin._base_tick_by_tick_reader import _BaseTickByTickReader


class BdiTickByTickVariableIncomeReader(_BaseTickByTickReader):
    """Reader for the trade by trade of variable income.

    Attributes
    ----------
    int_file_type : int
        ``2``.
    cls_contract : FileContract
        The file's twelve columns.
    """

    int_file_type = 2
    cls_contract = BDI_TICK_BY_TICK_VARIABLE_INCOME
