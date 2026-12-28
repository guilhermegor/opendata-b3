"""Pesquisa por Pregão spot scenarios (``CenariosTipoSpot{yymmdd}.zip``).

B3's spot-type risk scenarios hold, per risk factor, one value under 10,000 scenarios and 11
holding-period days. The ZIP is ~250 MB with one member per factor, read by HTTP range: only the
members, and only the bytes, asked for. It holds ``SCENARIO_SPOT_*`` members and also
``SCENARIO_PRICE_*`` members, which B3's layout does not mention; both have the same record and
are read alike.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.spot_scenarios import (
    SPOT_SCENARIOS,
)
from opendata_b3.search_trading_session._base_risk_scenarios_reader import (
    RiskScenariosSpec,
    _BaseRiskScenariosReader,
)


_URL_BASE = "https://download.bmfbovespa.com.br/FTP/IPNv2/RISCO/CenariosTipoSpot"


class SpotScenariosReader(_BaseRiskScenariosReader):
    """Reader for B3's spot-type risk scenarios, by HTTP byte range.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to keep the downloaded ``FP`` zip used for factor names. Scenario
        bytes are never written to disk.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Retry schedule for the range requests and the ``FP`` download.
    on_fp_error : {"null", "raise"}, optional
        What :meth:`list_factors` does when the ``FP`` name lookup fails: ``"null"`` (default)
        leaves ``NAME`` null and records the reason in ``NAME_STATUS``; ``"raise"`` re-raises.
    """

    _SPEC = RiskScenariosSpec(
        str_url_base=_URL_BASE,
        cls_contract=SPOT_SCENARIOS,
        tuple_decimal_cols=("VALOR_EM_PHI1", "VALOR_EM_PHI2"),
    )
