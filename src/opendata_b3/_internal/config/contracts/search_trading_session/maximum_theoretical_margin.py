"""Data contract — maximum theoretical margin (``MT{yymmdd}.zip``).

Source of truth: B3's ``MargemteoricaMaxima-Atualizado2.xlsx`` (sheet ``MARGEM TEÓRICA MÁXIMA``),
confirmed against real sessions from 2025-11-28 to 2026-12-07 (``MT261207``: 78,331 instruments,
783,310 holding-day records). Not the legacy ``RILMargemMaxima.xls`` product.

The file is a ``;`` CSV of two record kinds under a 3-field header
(``aaaa-mm-dd;maximumTheoreticalMargin;1``): ``INSTRUMENT`` (identity and reference price) followed
by ten ``MTM`` records (one per holding day). The reader flattens them to one row per
(instrument, holding day).

Columns: ``DATA``, ``IDENTIFICACAO_DO_INSTRUMENTO``, ``ORIGEM_DO_INSTRUMENTO``,
``IDENTIFICACAO_DA_CAMARA``, ``PRECO_DE_REFERENCIA``, ``CODIGO_DE_NEGOCIACAO``, ``HOLDING_DAY``,
``MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1``, ``MARGEM_TEORICA_MAXIMA_VENDIDA_PHI1``,
``VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI1`` and
``VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI2``.

This is a **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


MAXIMUM_THEORETICAL_MARGIN = FileContract(
    "Pesquisa por Pregão Maximum Theoretical Margin",
    "maximum_theoretical_margin",
    (
        "DATA",
        "IDENTIFICACAO_DO_INSTRUMENTO",
        "ORIGEM_DO_INSTRUMENTO",
        "IDENTIFICACAO_DA_CAMARA",
        "PRECO_DE_REFERENCIA",
        "CODIGO_DE_NEGOCIACAO",
        "HOLDING_DAY",
        "MARGEM_TEORICA_MAXIMA_COMPRADA_PHI1",
        "MARGEM_TEORICA_MAXIMA_VENDIDA_PHI1",
        "VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI1",
        "VALOR_MINIMO_DE_CREDITO_DE_MARGEM_COLATERAL_PHI2",
    ),
    (),
    bool_full_column=True,
)
