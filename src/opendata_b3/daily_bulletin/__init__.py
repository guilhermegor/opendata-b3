"""Boletim Diário do Pregão (BDI) — B3's daily trading bulletin datasets.

Source: ``arquivos.b3.com.br/bdi/…``. This is the largest of the library's six macro-sections
(41 datasets), and the most homogeneous — every member is a CSV/ZIP download over the same
lifecycle — which is why it carries a section-local Template-Method base
(``_base_bdi_reader``) rather than each reader composing the seams itself.

Sub-families follow B3's own naming: ``btb`` (securities lending), ``derivatives``,
``equities``, ``fixed_income``, ``indexes``, ``securities``, ``stocks``, ``operations``.

Every concrete reader is public from **this section path, and only from here** — ``from
opendata_b3.daily_bulletin import BdiStocksSummaryReader``. The package root exports no readers
(issue #163, 0.2.0).
"""

from opendata_b3._internal.utils.discovery import discover_exports


# Readers are found on disk (every public module of this section), never listed by hand: adding a
# reader edits no list here. tests/unit/test_api_boundary.py re-derives the set from source.
__all__ = list(discover_exports(__name__, iter_path=__path__, dict_namespace=globals()))
