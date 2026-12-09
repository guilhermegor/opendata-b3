"""Data contract — other daily liquidity limits (``LA{yymmdd}.zip``, ``LLDAdicional.txt``).

Layout document: B3's ``Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx`` (sheet "Limites de
Liquidez Diária"), linked from "Layout dos arquivos" as "Layout Limites de Liquidez Diária". It is
the **only** layout the page publishes for the liquidity limits and it describes the ``LD`` file
(:data:`DAILY_LIQUIDITY_LIMITS`); there is no separate layout for the ``LA`` ("Adicional") file.

The file is headerless: a first line holding only the session date (``dd/mm/aaaa``, the layout's
``Data``), then one record per instrument. Column names follow B3's layout labels (accents
dropped, connectives removed): ``IDENTIFICACAO_CAMARA``, ``ORIGEM_INSTRUMENTO``,
``IDENTIFICACAO_INSTRUMENTO``, ``SIMBOLO_INSTRUMENTO`` and ``LIMITE_LIQUIDEZ`` (numeric ``13.4``,
an exact ``Decimal``), then one more field the layout does not have.

Divergence from the layout, measured on five real sessions (``LA251128``, ``LA260302``,
``LA260729``, ``LA260821``, ``LA261207``; 7,045 to 9,147 records each):

* The layout documents five fields; every record carries **six** and none ends in a ``;``
  terminator (the layout's examples do).
* The fifth field, matched to ``Limite de Liquidez`` by position, is ``0`` in every record of
  every session. The sixth is non-zero in 40 to 48 records per session (the DDI futures, for
  example ``DDIF27``) and an integer everywhere.
* ``INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL`` is that sixth field. It is not in any B3 document and
  its name is inferred from the data: on ``2026-12-07`` every instrument of the ``LA`` file is
  also in the ``LD`` file, and for ``DDIF28``, ``DDIF29``, ``DDIF30``, ``DDIF31`` and ``DDIF35``
  the sixth field equals that instrument's ``LD`` ``Limite de Liquidez``, while ``DDIF27`` differs
  (``15180`` against ``280``), so it reads as an additional per-instrument limit. Confidence is
  moderate; it is typed ``Decimal`` like the limit it resembles.

This is a **full-column** contract: the file carries exactly these fields.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


OTHER_DAILY_LIQUIDITY_LIMITS = FileContract(
    "Pesquisa por Pregão Other Daily Liquidity Limits",
    "other_daily_liquidity_limits",
    (
        "DATA",
        "IDENTIFICACAO_CAMARA",
        "ORIGEM_INSTRUMENTO",
        "IDENTIFICACAO_INSTRUMENTO",
        "SIMBOLO_INSTRUMENTO",
        "LIMITE_LIQUIDEZ",
        "INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL",
    ),
    (),
    bool_full_column=True,
)
