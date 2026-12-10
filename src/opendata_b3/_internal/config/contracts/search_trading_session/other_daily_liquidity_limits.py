"""Data contract — other daily liquidity limits (``LA{yymmdd}.zip``, ``LLDAdicional.txt``).

Layout document: B3's ``Layout-Limites-de-Liquidez-Diaria-Atualizado.xlsx`` (sheet "Limites de
Liquidez Diária"), linked from "Layout dos arquivos" as "Layout Limites de Liquidez Diária". It is
the **only** layout the page publishes for the liquidity limits and it describes the ``LD`` file
(:data:`DAILY_LIQUIDITY_LIMITS`); there is no separate layout for the ``LA`` ("Adicional") file.

The file is headerless: a first line holding only the session date (``dd/mm/aaaa``, the layout's
``Data``), then one record per instrument. Column names follow B3's layout labels (accents
dropped, connectives removed): ``IDENTIFICACAO_CAMARA``, ``ORIGEM_INSTRUMENTO``,
``IDENTIFICACAO_INSTRUMENTO`` and ``SIMBOLO_INSTRUMENTO``. The last two fields are not in the
layout and take the ``INFERIDO_`` prefix: ``INFERIDO_CAMPO_5`` (text) and
``INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL`` (numeric ``13.4`` like the ``LD`` limit, an exact
``Decimal``).

Divergence from the layout, measured on five real sessions (``LA251128``, ``LA260302``,
``LA260729``, ``LA260821``, ``LA261207``; 7,045 to 9,147 records each):

* The layout documents five fields; every record carries **six** and none ends in a ``;``
  terminator (the layout's examples do).
* The layout puts ``Limite de Liquidez`` fifth. In this file the fifth field is ``0`` in every
  record of every session, and the **sixth** is non-zero in 40 to 48 records per session (the
  DDI futures, for example ``DDIF27``), an integer everywhere.
* The sixth field is **not** the ``LD`` ``Limite de Liquidez``. On the ``LA`` and ``LD`` files
  of ``2026-12-03``, ``-04``, ``-07``, ``-08`` and ``-09`` every instrument of ``LA`` is also in
  ``LD``, and for the 8,531 to 8,768 instruments with ``0`` in the sixth field ``LD`` holds a
  non-zero limit in all but 45 per session (for example ``DI1F27``: ``0`` against ``1066300``;
  ``999999999`` for most). Among the 42 instruments with a non-zero sixth field it equals the
  ``LD`` limit in 41 (``DDIF27`` is the exception: ``15180`` against ``280``), so the two agree
  only on a small subset. The file is called ``LLDAdicional``, and the sixth field fits an
  additional limit that is ``0`` when none applies; nothing in the data confirms it, hence
  ``INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL``.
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
        "INFERIDO_LIMITE_LIQUIDEZ_ADICIONAL",
    ),
    (),
    bool_full_column=True,
)
