"""Dados de mercado — datasets served by B3's listed-systems proxies.

Today: the theoretical portfolios of the Ibovespa, IBrA and IBrX 50 indices, read from
``sistemaswebb3-listados.b3.com.br/indexProxy``. Import a reader from this section path only.
"""

from opendata_b3._internal.utils.discovery import discover_exports


# Readers are found on disk (every public module of this section), never listed by hand: adding a
# reader edits no list here. tests/unit/test_api_boundary.py re-derives the set from source.
__all__ = list(discover_exports(__name__, iter_path=__path__, dict_namespace=globals()))
