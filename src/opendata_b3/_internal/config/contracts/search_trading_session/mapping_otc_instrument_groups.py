"""Data contract — mapping otc instrument groups (``MO{yymmdd}.zip``).

Source of truth: B3's ``MapeamentodeGruposdeInstrumentosOTC-Atualizado2.xlsx``
(sheet ``MAPEAMENTO INSTRUMENTOS OTC``),
confirmed against real ``MO`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DT_REF`` (the header record's date, broadcast to every row):
``RCRD_TP`` (fixed ``02``), the instrument group, the underlying's clearinghouse
(``BVMF``), id and origin, then the risk formula, FPR, qualifier id and qualifier
description.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


MAPPING_OTC_INSTRUMENT_GROUPS = FileContract(
    "Pesquisa por Pregão Mapping OTC Instrument Groups",
    "mapping_otc_instrument_groups",
    (
        "DT_REF",
        "RCRD_TP",
        "INSTRM_GRP_ID",
        "UNDRLYG_CHMBR_ID",
        "UNDRLYG_INSTRM_ID",
        "UNDRLYG_INSTRM_ORIGIN",
        "RISK_FRMLA_ID",
        "FPR_ID",
        "QLFR_ID",
        "QLFR_DESC",
    ),
    (),
    bool_full_column=True,
)
