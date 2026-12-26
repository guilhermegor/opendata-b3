"""Data contract — acceptance limits of variable-income and debenture collateral.

Source: the workbooks ``Limites de Ações, BDRs, Units, ETFs, ADRs, FIIs e
Debêntures_<Mês>_<AAAA>.xlsx`` in the ZIP linked from B3's page *Limites de renda variável e
fixa*. No layout document was found: the contract is the layout inferred from the file downloaded
on 2026-12-26. Each of the three sheets has the same header; the names are B3's own, because a
sheet is validated **as read**. A **full-column** contract: a column B3 adds later flows through
the read as text.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


WARRANTIES_STOCKS_UNITS_ETFS = FileContract(
    "Warranties - Stocks, units and ETFs",
    "warranties_stocks_units_etfs",
    ("Código", "ISIN", "Limite (quantidade)"),
    (),
    bool_full_column=True,
)
