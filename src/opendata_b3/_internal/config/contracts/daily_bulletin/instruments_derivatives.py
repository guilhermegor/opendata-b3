"""Data contract — BDI derivatives instruments (``InstrumentsDerivatives``).

The register of the exchange-traded derivatives (*Cadastro de instrumentos*, classification
*Derivativos de bolsa*) published in the Boletim Diário do Mercado: one row per instrument and
trading session, with its asset, market, expiration, trading window, ISIN, CFI code, contract
multiplier, exercise terms (options) and the legs of a strategy.

The layout is B3's glossary *Cadastro de Instrumentos (Listados)* (``Glossario
InstrumentsConsolidatedFile 2024.pdf``, version of 02/02/2024), compared with **live**
``InstrumentsDerivatives`` responses (sessions 2026-11-18 to 2026-12-09). The glossary describes
the 52 fields of the whole listed-instruments file; the table serves **39** of them, in the
glossary's own order, and every one of the 39 is defined there, so no column needs an
``INFERIDO_`` name. The 13 fields the table does not serve (``PureGoldWght``, ``DstrbtnId``,
``PricFctr``, ``DaysToSttlm``, ``SrsTpNm``, ``PrtcnFlg``, ``AutomtcExrcInd``, ``SpcfctnCd``,
``CrpnNm``, ``CorpActnStartDt``, ``CtdyTrtmntTpNm``, ``MktCptlstn`` and ``CorpGovnLvlNm``)
are absent from the live ``InstrumentsDerivatives`` payload (39-field header, measured on
2026-12-09); the glossary lists them for the whole file, and ``SrsTpNm``, ``PrtcnFlg`` and
``AutomtcExrcInd`` describe options on equities.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base (``RptDt`` becomes ``RPT_DT``, ``CFICd`` becomes ``CFICD``), so each column traces straight
back to the payload.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in
order, with ``bool_full_column=True``: a missing column raises ``ContractError`` on read, while a
column B3 adds still flows through to the frame. No job reports an added column yet: the
weekly contract-drift job compares only the BVBG.028 instruments layout, not the BDI tables.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: the table identifies instruments,
# not legal entities.
BDI_INSTRUMENTS_DERIVATIVES = FileContract(
    "BDI Instruments Derivatives",
    "bdi_instruments_derivatives",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "ASST",
        "ASST_DESC",
        "SGMT_NM",
        "MKT_NM",
        "SCTY_CTGY_NM",
        "XPRTN_DT",
        "XPRTN_CD",
        "TRADG_START_DT",
        "TRADG_END_DT",
        "BASE_CD",
        "CONVS_CRIT_NM",
        "MTRTY_DT_TRGT_PT",
        "REQRD_CONVS_IND",
        "ISIN",
        "CFICD",
        "DLVRY_NTCE_START_DT",
        "DLVRY_NTCE_END_DT",
        "OPTN_TP",
        "CTRCT_MLTPLR",
        "ASST_QTN_QTY",
        "ALLCN_RND_LOT",
        "TRADG_CCY",
        "DLVRY_TP_NM",
        "WDRWL_DAYS",
        "WRKG_DAYS",
        "CLNR_DAYS",
        "RLVR_BASE_PRIC_NM",
        "OPNG_FUTR_POS_DAY",
        "SD_TP_CD1",
        "UNDRLYG_TCKR_SYMB1",
        "SD_TP_CD2",
        "UNDRLYG_TCKR_SYMB2",
        "EXRC_PRIC",
        "OPTN_STYLE",
        "VAL_TP_NM",
        "PRM_UPFRNT_IND",
        "OPNG_POS_LMT_DT",
    ),
    (),
    bool_full_column=True,
)
