"""BDI trade by trade — every trade of a session in exchange derivatives.

The BDI's *Negócio a negócio* page. Its table ``TickByTickDerivatives`` answers HTTP 500, so the
source is the file with ``type=1`` of ``drp.b3.com.br/rapinegocios/tickercsv/``; see
:mod:`opendata_b3.daily_bulletin._base_tick_by_tick_reader` for the download and the checks.

Columns follow B3's glossary *Negócio a negócio - Listados* (15/05/2023) and the live file, which
adds ``TIPO_DO_CANAL``. ``PRECO_NEGOCIO`` is :class:`~decimal.Decimal` and can be negative.
``QUANTIDADE_NEGOCIADA`` is nullable ``Int64`` and is the quantity of the trade (the glossary
calls it the number of trades of the day, but each row is one trade). ``DATA_REFERENCIA`` and
``DATA_NEGOCIO`` are ``date`` and can differ. Every code is text, and ``HORA_FECHAMENTO`` stays
the nine digits ``HHMMSSNNN`` (UTC-3). A cancelled trade comes as a row with
``ACAO_ATUALIZACAO`` ``2``; no row is removed.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiTickByTickDerivativesReader

    for df in BdiTickByTickDerivativesReader(date(2026, 12, 22)).iter_trades():
        ...
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.tick_by_tick_derivatives import (
    BDI_TICK_BY_TICK_DERIVATIVES,
)
from opendata_b3.daily_bulletin._base_tick_by_tick_reader import _BaseTickByTickReader


class BdiTickByTickDerivativesReader(_BaseTickByTickReader):
    """Reader for the trade by trade of exchange derivatives.

    Attributes
    ----------
    int_file_type : int
        ``1``.
    cls_contract : FileContract
        The file's twelve columns.
    """

    int_file_type = 1
    cls_contract = BDI_TICK_BY_TICK_DERIVATIVES
