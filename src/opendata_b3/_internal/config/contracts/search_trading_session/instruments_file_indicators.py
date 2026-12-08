"""Data contract — indicator instruments (``II{yymmdd}.zip``, BVBG.029.02 ``IndicatorReport``).

Source of truth: *Catálogo de Mensagens e Arquivos — Cadastro de Instrumento* v2.6 (24/10/2017),
section ``BVBG.029.02 - IndicatorReport (bvmf.101.02)``. Confirmed against a real ``II261207.zip``
(2,764 indicators in the latest snapshot): every catalog field is present and populated.

One ``<Inds>`` record per indicator. Columns: the report parameters (``RPT_DT``, ``ACTVTY_IND``,
``FRQCY``, ``NET_POS_ID``, ``UPD_TP``; ``ACTVTY_IND``, ``NET_POS_ID`` and ``UPD_TP`` are constants
B3 does not use), the instrument identification (``OTHR_ID``, ``OTHR_ID_TP``, ``MKT_IDR_CD``),
the instrument information (``INSTRM_NM``, ``INSTRM_DESC``, ``SGMT``, ``MKT``, ``ASST``,
``SCTY_CTGY``) and the economic indicator details (``TP_CD``, ``ECNC_IND_DESC``, ``BASE_CD``,
``VAL_TP_CD``, ``NTRY_REF_CD``, ``DCML_PRCSN``, ``MTRTY``).

This is a **full-column** contract.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


INSTRUMENTS_FILE_INDICATORS = FileContract(
    "Pesquisa por Pregão Instruments File Indicators",
    "instruments_file_indicators",
    (
        "RPT_DT",
        "ACTVTY_IND",
        "FRQCY",
        "NET_POS_ID",
        "UPD_TP",
        "OTHR_ID",
        "OTHR_ID_TP",
        "MKT_IDR_CD",
        "INSTRM_NM",
        "INSTRM_DESC",
        "SGMT",
        "MKT",
        "ASST",
        "SCTY_CTGY",
        "TP_CD",
        "ECNC_IND_DESC",
        "BASE_CD",
        "VAL_TP_CD",
        "NTRY_REF_CD",
        "DCML_PRCSN",
        "MTRTY",
    ),
    (),
    bool_full_column=True,
)
