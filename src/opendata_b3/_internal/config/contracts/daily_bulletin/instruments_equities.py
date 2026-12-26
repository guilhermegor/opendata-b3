"""Data contract — BDI equities instruments (``InstrumentsEquities``).

The register of the equities-side instruments (*Cadastro de instrumentos*, classification
*Resumo de ações*) published in the Boletim Diário do Mercado: one row per instrument and trading
session — shares, units, BDRs, funds, ETFs, rights, odd-lot and block-trading lines, forwards and
the options on them — with its asset, segment, market, trading window, ISIN, CFI code, option
terms, settlement days, issuer name and market capitalisation.

The layout is B3's glossary *Cadastro de Instrumentos (Listados)* (``Glossario
InstrumentsConsolidatedFile 2024.pdf``, version of 02/02/2024), compared with **live**
``InstrumentsEquities`` responses (sessions 2026-11-18 and 2026-12-09). The glossary describes the
52 fields of the whole listed-instruments file; the table serves **31** of them, in the glossary's
own order, and every one of the 31 is defined there, so no column needs an ``INFERIDO_`` name.
Twelve of them are equities-only fields the sibling ``InstrumentsDerivatives`` table never serves:
``DstrbtnId``, ``PricFctr``, ``DaysToSttlm``, ``SrsTpNm``, ``PrtcnFlg``, ``AutomtcExrcInd``,
``SpcfctnCd``, ``CrpnNm``, ``CorpActnStartDt``, ``CtdyTrtmntTpNm``, ``MktCptlstn`` and
``CorpGovnLvlNm``. The other 21 fields of the glossary (``PureGoldWght`` and the derivatives
terms) are not served by this table.

Column names are the API's PascalCase field names converted to ``UPPER_SNAKE_CASE`` by the BDI
base (``RptDt`` becomes ``RPT_DT``, ``CFICd`` becomes ``CFICD``), so each column traces straight
back to the payload.

This is a **full-column** contract: ``tuple_required`` pins the source's complete header, in order,
with ``bool_full_column=True``. A missing column raises ``ContractError`` on read; a column B3 adds
flows through to the frame, untyped, and nothing reports it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


# str_name, str_source_key (routes provenance), tuple_required (the full header, in source
# order), tuple_cnpj_cols, bool_full_column. No CNPJ column: ``CrpnNm`` is the issuer's name, not
# its tax id.
BDI_INSTRUMENTS_EQUITIES = FileContract(
    "BDI Instruments Equities",
    "bdi_instruments_equities",
    (
        "RPT_DT",
        "TCKR_SYMB",
        "ASST",
        "ASST_DESC",
        "SGMT_NM",
        "MKT_NM",
        "SCTY_CTGY_NM",
        "XPRTN_DT",
        "TRADG_START_DT",
        "TRADG_END_DT",
        "ISIN",
        "CFICD",
        "OPTN_TP",
        "ALLCN_RND_LOT",
        "TRADG_CCY",
        "DLVRY_TP_NM",
        "EXRC_PRIC",
        "OPTN_STYLE",
        "PRM_UPFRNT_IND",
        "DSTRBTN_ID",
        "PRIC_FCTR",
        "DAYS_TO_STTLM",
        "SRS_TP_NM",
        "PRTCN_FLG",
        "AUTOMTC_EXRC_IND",
        "SPCFCTN_CD",
        "CRPN_NM",
        "CORP_ACTN_START_DT",
        "CTDY_TRTMNT_TP_NM",
        "MKT_CPTLSTN",
        "CORP_GOVN_LVL_NM",
    ),
    (),
    bool_full_column=True,
)
