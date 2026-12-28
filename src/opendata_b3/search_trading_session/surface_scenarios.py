"""Pesquisa por Pregão surface scenarios (``CenariosTipoSuperficie{yymmdd}.zip``).

B3's surface-type risk scenarios hold, per risk factor, the volatility surface under 10,000
scenarios and 11 holding-period days. The ZIP is ~24 GB with one member per factor, so this
reader never downloads it: it reads the ZIP's central directory and then only the members, and
only the bytes, it is asked for, by HTTP range (see ``_internal.utils.remote_zip``).

- ``list_factors`` -- the factors in the day's file, with sizes and names (the names come from
  the day's ``FP`` primitive-risk-factors file).
- ``read_day0`` -- holding-period day ``0`` of the chosen factors (default: all). Day 0 is the
  day's market surface; the layout does not say so, but in six full members it was identical
  across all scenarios. Costs ~25 KB per factor.
- ``iter_scenarios`` -- the **full** scenarios (all days, or chosen days) of the chosen factors,
  streamed in bounded chunks. A member reaches 117 MB compressed and 850 MB uncompressed, so ask
  for the factors you need.
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.search_trading_session.surface_scenarios import (
    SURFACE_SCENARIOS,
)
from opendata_b3.search_trading_session._base_risk_scenarios_reader import (
    RiskScenariosSpec,
    _BaseRiskScenariosReader,
)


_URL_BASE = "https://download.bmfbovespa.com.br/FTP/IPNv2/RISCO/CenariosTipoSuperficie"


class SurfaceScenariosReader(_BaseRiskScenariosReader):
    """Reader for B3's surface-type risk scenarios, by HTTP byte range.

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
        cls_contract=SURFACE_SCENARIOS,
        tuple_decimal_cols=("DELTA_PRECO_DE_EXERCICIO", "VALOR_EM_PHI1", "VALOR_EM_PHI2"),
    )
