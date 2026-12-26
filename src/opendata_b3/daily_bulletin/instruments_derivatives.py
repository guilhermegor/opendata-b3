"""BDI derivatives instruments — the register of the exchange-traded derivatives.

Reads B3's ``InstrumentsDerivatives`` table from the Boletim Diário do Mercado (*Cadastro de
instrumentos*, classification *Derivativos de bolsa*): one row per derivative instrument for a
given trading session, with the asset, market, expiration, trading window, ISIN, CFI code,
contract multiplier, exercise terms of an option and the legs of a strategy.

Everything but the declarations below is inherited from
:class:`~opendata_b3.daily_bulletin._base_bdi_reader._BaseBdiReader`.

Usage::

    from datetime import date
    from opendata_b3.daily_bulletin import BdiInstrumentsDerivativesReader

    df = BdiInstrumentsDerivativesReader(date(2026, 12, 9)).read()
"""

from __future__ import annotations

from opendata_b3._internal.config.contracts.daily_bulletin.instruments_derivatives import (
    BDI_INSTRUMENTS_DERIVATIVES,
)
from opendata_b3.daily_bulletin._base_bdi_reader import _BaseBdiReader


class BdiInstrumentsDerivativesReader(_BaseBdiReader):
    """Reader for the BDI derivatives instruments (``InstrumentsDerivatives``).

    Genuinely paginated: a session spans 10 pages on 2026-12-09 (9 500 rows, the last page with
    500), then an empty page, so ``int_max_pages`` is ``None``. The default order is already by
    ticker, but ``str_sort`` asks for ``TckrSymb`` anyway: it is unique per row (9 500 distinct
    tickers in 9 500 rows) and keeps page boundaries stable if B3 changes the default.

    The 39 columns follow B3's glossary *Cadastro de Instrumentos (Listados)* (version of
    02/02/2024), which defines 52 fields for the whole file; the table serves 39 of them in the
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
        The reference date, expiration, trading window, delivery notice window and the open
        positions limit date.
    dict_dtypes : dict of {str: str}
        ``BASE_CD`` (day-count basis, 252 or 360), ``ALLCN_RND_LOT``, ``WDRWL_DAYS``,
        ``WRKG_DAYS``, ``CLNR_DAYS`` and ``OPNG_FUTR_POS_DAY`` are whole numbers, nullable
        ``Int64``. The ``REQRD_CONVS_IND`` and ``PRM_UPFRNT_IND`` flags keep the source's text,
        including its mixed ``True``/``true`` spelling.
    list_decimal_cols : tuple of str
        The contract multiplier (``0.00025`` for a rate contract), the asset quotation quantity,
        the points at maturity and the exercise price, kept as exact :class:`decimal.Decimal`.
        Whole numbers arrive where decimals are usual and are kept exact too.
    """

    str_source_key = "bdi_instruments_derivatives"
    str_endpoint = "InstrumentsDerivatives"
    cls_contract = BDI_INSTRUMENTS_DERIVATIVES
    int_max_pages = None
    str_sort = "TckrSymb"
    list_date_cols = (
        "RPT_DT",
        "XPRTN_DT",
        "TRADG_START_DT",
        "TRADG_END_DT",
        "DLVRY_NTCE_START_DT",
        "DLVRY_NTCE_END_DT",
        "OPNG_POS_LMT_DT",
    )
    dict_dtypes = {  # noqa: RUF012 - declarative class-level config, matching the base's contract
        "TCKR_SYMB": "str",
        "ASST": "str",
        "ASST_DESC": "str",
        "SGMT_NM": "str",
        "MKT_NM": "str",
        "SCTY_CTGY_NM": "str",
        "XPRTN_CD": "str",
        "BASE_CD": "Int64",
        "CONVS_CRIT_NM": "str",
        "REQRD_CONVS_IND": "str",
        "ISIN": "str",
        "CFICD": "str",
        "OPTN_TP": "str",
        "ALLCN_RND_LOT": "Int64",
        "TRADG_CCY": "str",
        "DLVRY_TP_NM": "str",
        "WDRWL_DAYS": "Int64",
        "WRKG_DAYS": "Int64",
        "CLNR_DAYS": "Int64",
        "RLVR_BASE_PRIC_NM": "str",
        "OPNG_FUTR_POS_DAY": "Int64",
        "SD_TP_CD1": "str",
        "UNDRLYG_TCKR_SYMB1": "str",
        "SD_TP_CD2": "str",
        "UNDRLYG_TCKR_SYMB2": "str",
        "OPTN_STYLE": "str",
        "VAL_TP_NM": "str",
        "PRM_UPFRNT_IND": "str",
    }
    list_decimal_cols = ("MTRTY_DT_TRGT_PT", "CTRCT_MLTPLR", "ASST_QTN_QTY", "EXRC_PRIC")
