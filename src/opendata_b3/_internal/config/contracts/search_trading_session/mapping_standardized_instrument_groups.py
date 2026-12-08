"""Data contract — standardized instrument groups mapping (``MP{yymmdd}.zip``).

Source of truth: B3's layout document describes **nine** fields; the real file (every session
sampled from ``2026-01-05`` to ``2026-12-04``) carries **eleven**, and the last two are not in
the document. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by body records
``02;…``.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), ``INSTRM_GRP_ID``, ``RISK_FRMLA_ID``, ``FPR_ID``, ``QLFR_ID``,
``QLFR_DESC``, ``MATRTY_INTRVL_START_DT`` and ``MATRTY_INTRVL_END_DT`` (both usually empty),
``INDPNDT_FPR_INDCTR`` (0 or 1), then two fields **absent from B3's layout**,
``INFERIDO_CLASSE_TRATAMENTO_FPR`` and ``INFERIDO_ID_CONJUNTO_FPR``.

Both names are inferred from the data, not from B3, and kept as read (nullable ``Int64``; null
for the nine-field files). Evidence, 53,379 records of five 2026 sessions:
``INFERIDO_CLASSE_TRATAMENTO_FPR`` takes 0 (94%), 1 and 2; it equals 1 exactly where
``INDPNDT_FPR_INDCTR`` is 1, and 2 only for 89 records of risk formulas 61 and 10 (qualifiers
asset, interest rate, volatility, forward curve), which are never independent.
``INFERIDO_ID_CONJUNTO_FPR`` is 0 for every record unless the class is 2, then 1 to 5, spread over
the same qualifiers, so it looks like a set index within that class. Confidence is low.

This is a **full-column** contract: the file publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


MAPPING_STANDARDIZED_INSTRUMENT_GROUPS = FileContract(
    "Pesquisa por Pregão Mapping Standardized Instrument Groups",
    "mapping_standardized_instrument_groups",
    (
        "DT_REF",
        "RCRD_TP",
        "INSTRM_GRP_ID",
        "RISK_FRMLA_ID",
        "FPR_ID",
        "QLFR_ID",
        "QLFR_DESC",
        "MATRTY_INTRVL_START_DT",
        "MATRTY_INTRVL_END_DT",
        "INDPNDT_FPR_INDCTR",
        "INFERIDO_CLASSE_TRATAMENTO_FPR",
        "INFERIDO_ID_CONJUNTO_FPR",
    ),
    (),
    bool_full_column=True,
)
