"""BDI equities instruments — the register of the equities-side instruments.

Reads B3's ``InstrumentsEquities`` table from the Boletim Diário do Mercado (*Cadastro de
instrumentos*, classification *Resumo de ações*): one row per instrument for a given trading
session — shares, units, BDRs, funds, ETFs, rights, odd-lot and block-trading lines, forwards and
the options on them — with the asset, segment, market, trading window, ISIN, CFI code, option
terms, settlement days, issuer name and market capitalisation.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiInstrumentsEquitiesReader

    df = BdiInstrumentsEquitiesReader(date(2026, 12, 9)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.instruments_equities import (
    BDI_INSTRUMENTS_EQUITIES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiInstrumentsEquitiesReader(_BaseBdiReader):
    """Reader for the BDI equities instruments (``InstrumentsEquities``).

    Genuinely paginated and heavy: a session spans 72 pages on 2026-12-09 (71 958 rows, the last
    page with 958), then an empty page, so ``int_max_pages`` is ``None``. The default order is
    already by ticker, but ``str_sort`` asks for ``TckrSymb`` anyway: it is unique per row
    (71 958 distinct tickers in 71 958 rows) and keeps page boundaries stable if B3 changes the
    default.

    The 31 columns follow B3's glossary *Cadastro de Instrumentos (Listados)* (version of
    02/02/2024), which defines 52 fields for the whole file; the table serves 31 of them in the
    glossary's order, and live responses agree on count, order and meaning.

    Attributes
    ----------
    str_source_key : str
        Provenance source key for this dataset.
    str_endpoint : str
        B3's table name under ``arquivos.b3.com.br/bdi/table``.
    cls_contract : FileContract
        The columns a consumer may rely on.
    int_max_pages : None
        Read until the source returns an empty page.
    str_sort : str
        Sort sent as ``?sort=``; the ticker identifies one row.
    list_date_cols : tuple of str
        The reference date, expiration, trading window and corporate-action start. B3 uses
        ``9999-12-31`` as the "no end" sentinel; it is kept as that date, never dropped.
    dict_dtypes : dict of {str: str}
        ``ALLCN_RND_LOT``, ``DSTRBTN_ID`` and ``DAYS_TO_STTLM`` are whole numbers, nullable
        ``Int64``. ``PRM_UPFRNT_IND``, ``PRTCN_FLG`` and ``AUTOMTC_EXRC_IND`` keep the source's
        lowercase ``true``/``false`` text.
    list_decimal_cols : tuple of str
        The exercise price (``23.25`` beside ``1500``), the price factor and the market
        capitalisation, kept as exact :class:`decimal.Decimal`. Whole numbers arrive where
        decimals are usual and are kept exact too.
    """

    str_source_key = "bdi_instruments_equities"
    str_endpoint = "InstrumentsEquities"
    cls_contract = BDI_INSTRUMENTS_EQUITIES
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = (
        "RPT_DT",
        "XPRTN_DT",
        "TRADG_START_DT",
        "TRADG_END_DT",
        "CORP_ACTN_START_DT",
    )
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "ASST": "str",
        "ASST_DESC": "str",
        "SGMT_NM": "str",
        "MKT_NM": "str",
        "SCTY_CTGY_NM": "str",
        "ISIN": "str",
        "CFICD": "str",
        "OPTN_TP": "str",
        "ALLCN_RND_LOT": "Int64",
        "TRADG_CCY": "str",
        "DLVRY_TP_NM": "str",
        "OPTN_STYLE": "str",
        "PRM_UPFRNT_IND": "str",
        "DSTRBTN_ID": "Int64",
        "DAYS_TO_STTLM": "Int64",
        "SRS_TP_NM": "str",
        "PRTCN_FLG": "str",
        "AUTOMTC_EXRC_IND": "str",
        "SPCFCTN_CD": "str",
        "CRPN_NM": "str",
        "CTDY_TRTMNT_TP_NM": "str",
        "CORP_GOVN_LVL_NM": "str",
    }
    list_decimal_cols = ("EXRC_PRIC", "PRIC_FCTR", "MKT_CPTLSTN")
