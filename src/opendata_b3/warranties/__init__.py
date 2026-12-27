"""Garantias — collateral the B3 clearing house accepts, read from its *Garantias aceitas* page.

Today: the Brazilian sovereign bonds and the international securities (both from the page
*Garantias aceitas*), and the acceptance limits of stocks, units, ETFs and other assets (from the
page *Limites de renda variável e fixa*). Import a reader from this section path only.
"""

from opendata_b3._internal.utils.discovery import discover_exports


# Readers are found on disk (every public module of this section), never listed by hand: adding a
# reader edits no list here. tests/unit/test_api_boundary.py re-derives the set from source.
__all__ = list(discover_exports(__name__, iter_path=__path__, dict_namespace=globals()))
