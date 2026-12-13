"""Data contract — maximum theoretical margin (``MT{yymmdd}.zip``).

Source of truth: B3's ``MargemteoricaMaxima-Atualizado2.xlsx`` (sheet ``MARGEM TEÓRICA MÁXIMA``),
confirmed against real sessions from 2025-11-28 to 2026-12-07 (``MT261207``: 78,331 instruments,
783,310 holding-day records). Not the legacy ``RILMargemMaxima.xls`` product.

The file is a ``;`` CSV of two record kinds under a 3-field header
(``aaaa-mm-dd;maximumTheoreticalMargin;1``): ``INSTRUMENT`` (identity and reference price) followed
by ten ``MTM`` records (one per holding day). The reader flattens them to one row per
(instrument, holding day).

Columns: ``DT_REF``, ``INSTRM_ID``, ``INSTRM_ORIGIN``, ``CLRG_HOUSE_ID``, ``REF_PRIC``,
``TCKR_SYMB``, ``HLDG_DAY``, ``MAX_THEOR_MRGN_BUY_PHI1``, ``MAX_THEOR_MRGN_SELL_PHI1``,
``MIN_MRGN_CRDT_COLTRL_PHI1`` and ``MIN_MRGN_CRDT_COLTRL_PHI2``.

This is a **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


MAXIMUM_THEORETICAL_MARGIN = FileContract(
    "Pesquisa por Pregão Maximum Theoretical Margin",
    "maximum_theoretical_margin",
    (
        "DT_REF",
        "INSTRM_ID",
        "INSTRM_ORIGIN",
        "CLRG_HOUSE_ID",
        "REF_PRIC",
        "TCKR_SYMB",
        "HLDG_DAY",
        "MAX_THEOR_MRGN_BUY_PHI1",
        "MAX_THEOR_MRGN_SELL_PHI1",
        "MIN_MRGN_CRDT_COLTRL_PHI1",
        "MIN_MRGN_CRDT_COLTRL_PHI2",
    ),
    (),
    bool_full_column=True,
)
