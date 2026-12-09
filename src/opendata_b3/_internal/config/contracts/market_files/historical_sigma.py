"""Data contract — historical sigma (``securitiesVolatilityProxy/GetListVolatilities``).

B3 publishes no layout document for this endpoint: the contract is the JSON the listed-systems
volatility page itself returns, captured live on 2026-12-08 (447 rows: the Ibovespa plus 446
securities). Each ``results[]`` row carries eleven keys and nothing else.

Names are the source's own JSON keys in upper-snake (``standardDeviation1`` ->
``STANDARD_DEVIATION1``); B3's page labels (``Desvio Padrão``, ``Volatilidade Anualizada (%)``)
are not used. The trailing number is the window in **months** (1, 3, 6, 12), per the page's own
i18n file. The Ibovespa row has an empty ``CODE`` and ``SERIE``.

This is a **subset** contract (``bool_full_column=False``): it requires the columns every row
carries today.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


HISTORICAL_SIGMA = FileContract(
    "Historical Sigma",
    "historical_sigma",
    (
        "CODE",
        "TRADING_NAME",
        "SERIE",
        "STANDARD_DEVIATION1",
        "ANNUALIZED_VOLATILITY1",
        "STANDARD_DEVIATION3",
        "ANNUALIZED_VOLATILITY3",
        "STANDARD_DEVIATION6",
        "ANNUALIZED_VOLATILITY6",
        "STANDARD_DEVIATION12",
        "ANNUALIZED_VOLATILITY12",
    ),
    (),
)
