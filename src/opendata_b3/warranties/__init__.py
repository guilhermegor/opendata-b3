"""Garantias — collateral the B3 clearing house accepts, read from its *Garantias aceitas* page.

Today: the Brazilian sovereign bonds (``Títulos Públicos Federais``). The international securities
and the stocks, units and ETFs are the sibling readers of the same page. Import a reader from this
section path only.
"""

from opendata_b3.warranties.warranties_br_sovereign_bonds import WarrantiesBrSovereignBondsReader


__all__ = ["WarrantiesBrSovereignBondsReader"]
