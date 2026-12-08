"""Data contract — index report (``IR{yymmdd}.zip``, BVBG.087.01).

B3's ``IR{yymmdd}.zip`` is a ZIP inside a ZIP holding one BVBG.087.01 ``IndexReport`` XML
(``bvmf.218.01`` v1.0, *Catálogo de Mensagens e Arquivos — Preços e Índices* v1.3, 07/10/2021).
The message is a single ``<IndxRpt>`` whose repeating blocks are siblings: ``IndxInf`` (indices,
``[1..*]``), ``IOPVInf`` (ETF indicative portfolio values, ``[1..*]``) and ``BDRInf`` (BDR
reference prices, ``[1..*]``). The reader returns one row per block occurrence, with ``BLK_NM``
saying which block it came from.

Columns come from the catalog's field tables and were checked against a real ``IR261204.zip``
(43 ``IndxInf``, 72 ``IOPVInf``, 1,123 ``BDRInf``): every element and attribute present in the
file is in the catalog, and none declared by the catalog is missing from it. A column is null on
the rows of a block that does not declare it, never for the whole frame.

This is a **subset** contract (``bool_full_column=False``): it requires the columns that are
``[1..1]`` in all three blocks, plus the report date. The prices a block may omit (``[0..1]``)
flow through as typed columns without being required.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


INDEX_REPORT = FileContract(
    "Pesquisa por Pregão Index Report",
    "index_report",
    (
        "TRAD_DT",
        "TCKR_SYMB",
        "OTHR_ID",
        "OTHR_ID_TP",
        "MKT_IDR_CD",
    ),
    (),
)
