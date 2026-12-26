"""Garantias — collateral the B3 clearing house accepts, read from its *Garantias aceitas* page.

Today: the Brazilian sovereign bonds (``Títulos Públicos Federais``). The international securities
and the stocks, units and ETFs are the sibling readers of the same page. Import a reader from this
section path only.
"""

from opendata_b3._internal.utils.discovery import discover_exports


# Readers are found on disk (every public module of this section), never listed by hand: adding a
# reader edits no list here. tests/unit/test_api_boundary.py re-derives the set from source.
__all__ = discover_exports(__name__, __path__, globals())
