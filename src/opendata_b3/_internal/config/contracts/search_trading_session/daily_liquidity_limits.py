"""Data contract — daily liquidity limits (``LD{yymmdd}.zip``, ``LLD.txt``).

Layout document: B3's ``Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx``, linked from "Layout
dos arquivos" (limit declared ``Numérico 13.4``). Pinned to a real ``LD261204`` file (100,153
records) and the migrated stpstone reader, which named the five fields ``ID_CAMARA``,
``ORIGMEM_INSTRUMENTO``, ``ID_INSTRUMENTO``, ``SIMBOLO_INSTRUMENTO`` and ``LIMITE_LIQUIDEZ``.
The file is headerless: a first line holding only the session date
(``dd/mm/aaaa``), then one record per instrument. Every record ends in a ``;`` that is a
terminator, not a sixth column.

Columns, in file order, after ``DATA`` (the first line's date, broadcast to every row):
``IDENTIFICACAO_DA_CAMARA`` (``BVMF`` in the observed file), ``ORIGEM_DO_INSTRUMENTO`` (``8`` in
the observed file), ``IDENTIFICACAO_DO_INSTRUMENTO``, ``SIMBOLO_DO_INSTRUMENTO`` and
``LIMITE_DE_LIQUIDEZ`` (an exact ``Decimal``, 4 decimal places per the layout).

This is a **full-column** contract: the file carries exactly these fields.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DAILY_LIQUIDITY_LIMITS = FileContract(
    "Pesquisa por Pregão Daily Liquidity Limits",
    "daily_liquidity_limits",
    (
        "DATA",
        "IDENTIFICACAO_DA_CAMARA",
        "ORIGEM_DO_INSTRUMENTO",
        "IDENTIFICACAO_DO_INSTRUMENTO",
        "SIMBOLO_DO_INSTRUMENTO",
        "LIMITE_DE_LIQUIDEZ",
    ),
    (),
    bool_full_column=True,
)
