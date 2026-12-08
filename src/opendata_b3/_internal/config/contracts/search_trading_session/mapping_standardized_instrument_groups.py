"""Data contract — standardized instrument groups mapping (``MP{yymmdd}.zip``).

Source of truth: B3's layout document describes **nine** fields; the real file (every session
sampled from ``2026-01-05`` to ``2026-12-04``) carries **eleven**, and the last two are not in
the document. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by body records
``02;…``.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), ``INSTRM_GRP_ID``, ``RISK_FRMLA_ID``, ``FPR_ID``, ``QLFR_ID``,
``QLFR_DESC``, ``MATRTY_INTRVL_START_DT`` and ``MATRTY_INTRVL_END_DT`` (both usually empty),
``INDPNDT_FPR_INDCTR`` (0 or 1), then the two **undocumented** fields ``UNDOC_1`` and ``UNDOC_2``.

The two undocumented names are provisional: the data does not settle what they mean, so they are
kept as read (nullable ``Int64``), never reinterpreted.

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
        "UNDOC_1",
        "UNDOC_2",
    ),
    (),
    bool_full_column=True,
)
