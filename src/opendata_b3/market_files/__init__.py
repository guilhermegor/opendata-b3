"""Arquivos de mercado — calendars and snapshots read from B3's institutional pages.

Today: the options settlement calendar and the *Pesquisa por pregão* update time series.
Import a reader from this section path only.
"""

from opendata_b3._internal.utils.discovery import discover_exports


__all__ = list(discover_exports(__name__, iter_path=__path__, dict_namespace=globals()))
