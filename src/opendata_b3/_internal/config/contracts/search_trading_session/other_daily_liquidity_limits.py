"""Data contract — other daily liquidity limits (``LA{yymmdd}.zip``, ``LLDAdicional.txt``).

Layout document: B3's ``Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx`` (sheet "Limites de
Liquidez Diária"), linked from "Layout dos arquivos" as "Layout Limites de Liquidez Diária". It is
the **only** layout the page publishes for the liquidity limits and it describes the ``LD`` file
(:data:`DAILY_LIQUIDITY_LIMITS`); there is no separate layout for the ``LA`` ("Adicional") file.

The file is headerless: a first line holding only the session date (``dd/mm/aaaa``, the layout's
``Data``), then one record per instrument. Column names follow B3's layout labels (accents
dropped, connectives removed): ``IDENTIFICACAO_CAMARA``, ``ORIGEM_INSTRUMENTO``,
``IDENTIFICACAO_INSTRUMENTO``, ``SIMBOLO_INSTRUMENTO`` and ``LIMITE_LIQUIDEZ`` (numeric ``13.4``,
an exact ``Decimal``).

Divergence from the layout, measured on five real sessions (``LA251128``, ``LA260302``,
``LA260729``, ``LA260821``, ``LA261207``; 7,045 to 9,147 records each):

* The layout documents five fields; every record carries **six** and none ends in a ``;``
  terminator (the layout's examples do).
* The layout puts ``Limite de Liquidez`` fifth. In this file the fifth field is ``0`` in every
  record of every session, and the **sixth** carries the limit: it is non-zero in 40 to 48
  records per session (the DDI futures, for example ``DDIF27``), an integer everywhere. On
  ``2026-12-07`` every instrument of the ``LA`` file is also in the ``LD`` file, and for 41 of
  the 42 instruments with a non-zero sixth field it equals that instrument's ``LD``
  ``Limite de Liquidez`` (``DDIF27`` is the exception: ``15180`` against ``280``). So the sixth
  field is read as ``LIMITE_LIQUIDEZ``, matched by value, not by position.
* ``INFERIDO_CAMPO_5`` is the fifth field. It is not in any B3 document and nothing in the data
  says what it measures (always ``0``), so it takes the positional name and is kept as text.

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
        "INFERIDO_CAMPO_5",
        "LIMITE_LIQUIDEZ",
    ),
    (),
    bool_full_column=True,
)
