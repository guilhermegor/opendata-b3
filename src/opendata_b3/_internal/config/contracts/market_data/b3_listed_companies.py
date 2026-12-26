"""Data contract — B3 listed companies (``listedCompaniesProxy/CompanyCall/GetInitialCompanies``).

B3 publishes no layout document: the contract is the JSON the proxy returns, probed live on
2026-12-08 (3,581 companies). Columns are the source's own JSON keys in upper-snake, never
translated (``codeCVM`` -> ``CODE_CVM``). Join to the CVM registry on ``CODE_CVM`` = ``CD_CVM``.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


B3_LISTED_COMPANIES = FileContract(
    "B3 Listed Companies",
    "b3_listed_companies",
    (
        "CODE_CVM",
        "ISSUING_COMPANY",
        "COMPANY_NAME",
        "TRADING_NAME",
        "CNPJ",
        "MARKET_INDICATOR",
        "TYPE_BDR",
        "DATE_LISTING",
        "STATUS",
        "SEGMENT",
        "SEGMENT_ENG",
        "TYPE",
        "MARKET",
    ),
    (),
)
