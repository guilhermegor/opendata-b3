"""Pesquisa por Pregão price report — ``PR{yymmdd}.zip`` (BVBG.086.01).

B3's end-of-day price file, laid out by the *Catálogo de Mensagens e Arquivos — Preços e Índices*
v1.3 (07/10/2021, message ``bvmf.217.01`` v1.1). Each ``<PricRpt>`` record is one instrument's
trading summary — prices, volumes, trade counts, open interest and the adjustment quotes of
derivatives — and becomes one row.

Every amount's currency travels in a companion ``<COL>_CCY`` column, because ISO-20022 carries it
as an attribute of the amount. Nearly every field is optional (``[0..1]``, rule R2): a column an
instrument does not send is null on its row.

The download, the nested ZIP and the choice among snapshots are inherited from
:class:`~opendata_b3.search_trading_session._base_instruments_file_reader._BaseInstrumentsFileReader`
(the PR archive has the same envelope and the same ``BizGrpDtls/CreDtAndTm`` header, as the IR one
does). The base's instrument projection is unused and ``read`` is replaced only because the base
hard-wires the ``Instrm`` row tag.

The header's ``TtlNbOfMsg`` **is** a record count here (50,616 in all four snapshots of
``PR261207``, equal to the ``PricRpt`` parsed), so a truncated download is rejected by it. An
instrument is one row per ``(TRAD_DT, OTHR_ID, DAYS_TO_STTLM)``: a term-market instrument repeats
once per settlement term, and a future trading on the next session's date repeats under it.

``_AMOUNTS``: Amounts (``…CurrencyAnd…DecimalAmount``): column -> tag under FinInstrmAttrbts,
catalog order.

``_QUANTITIES``: Quantities and rates (``…DecimalQuantity``): no currency, exact decimals all the
same.

``_TEXTS``: Text attributes (``Max…Text``): kept as the source sent them.
"""

from __future__ import annotations

import pandas as pd

from opendata_b3._internal.config.contracts.search_trading_session.price_report import PRICE_REPORT
from opendata_b3._internal.utils import http_downloader
from opendata_b3._internal.utils.provenance import (
    hash_artifact,
    resolve_package_version,
    stamp_provenance,
)
from opendata_b3._internal.utils.raw_workspace import raw_workspace
from opendata_b3._internal.utils.xml_reader import XmlLayout, read_xml
from opendata_b3.search_trading_session._base_instruments_file_reader import (
    _DECLARED_COUNT_PATH,
    _DISTRIBUTION_NAME,
    _BaseInstrumentsFileReader,
)
from opendata_b3.search_trading_session._base_pregao_reader import PREGAO_DOWNLOAD_BASE


_ROW_TAG: str = "PricRpt"

_AMOUNTS: dict[str, str] = {
    "NTL_FIN_VOL": "NtlFinVol",
    "INTL_FIN_VOL": "IntlFinVol",
    "BEST_BID_PRIC": "BestBidPric",
    "BEST_ASK_PRIC": "BestAskPric",
    "FRST_PRIC": "FrstPric",
    "MIN_PRIC": "MinPric",
    "MAX_PRIC": "MaxPric",
    "TRAD_AVRG_PRIC": "TradAvrgPric",
    "LAST_PRIC": "LastPric",
    "NTL_RGLR_VOL": "NtlRglrVol",
    "NTL_NON_RGLR_VOL": "NtlNonRglrVol",
    "INTL_RGLR_VOL": "IntlRglrVol",
    "INTL_NON_RGLR_VOL": "IntlNonRglrVol",
    "ADJSTD_QT": "AdjstdQt",
    "ADJSTD_QT_TAX": "AdjstdQtTax",
    "PRVS_ADJSTD_QT": "PrvsAdjstdQt",
    "PRVS_ADJSTD_QT_TAX": "PrvsAdjstdQtTax",
    "VARTN_PTS": "VartnPts",
    "EQVT_VAL": "EqvtVal",
    "ADJSTD_VAL_CTRCT": "AdjstdValCtrct",
    "MAX_TRAD_LMT": "MaxTradLmt",
    "MIN_TRAD_LMT": "MinTradLmt",
}

_QUANTITIES: dict[str, str] = {
    "OPN_INTRST": "OpnIntrst",
    "FIN_INSTRM_QTY": "FinInstrmQty",
    "RGLR_TXS_QTY": "RglrTxsQty",
    "NON_RGLR_TXS_QTY": "NonRglrTxsQty",
    "RGLR_TRADD_CTRCTS": "RglrTraddCtrcts",
    "NON_RGLR_TRADD_CTRCTS": "NonRglrTraddCtrcts",
    "OSCN_PCTG": "OscnPctg",
}

_TEXTS: dict[str, str] = {
    "MKT_DATA_STRM_ID": "MktDataStrmId",
    "ADJSTD_QT_STIN": "AdjstdQtStin",
    "PRVS_ADJSTD_QT_STIN": "PrvsAdjstdQtStin",
}

_ATTRS = "FinInstrmAttrbts"

_PATHS: dict[str, tuple[str, ...]] = {
    "TRAD_DT": ("TradDt/Dt",),
    "TCKR_SYMB": ("SctyId/TckrSymb",),
    "OTHR_ID": ("FinInstrmId/OthrId/Id",),
    "OTHR_ID_TP": ("FinInstrmId/OthrId/Tp/Prtry",),
    "MKT_IDR_CD": ("FinInstrmId/PlcOfListg/MktIdrCd",),
    "DAYS_TO_STTLM": ("TradDtls/DaysToSttlm",),
    "TRAD_QTY": ("TradDtls/TradQty",),
}
for _str_col, _str_tag in {**_TEXTS, **_QUANTITIES}.items():
    _PATHS[_str_col] = (f"{_ATTRS}/{_str_tag}",)
for _str_col, _str_tag in _AMOUNTS.items():
    _PATHS[_str_col] = (f"{_ATTRS}/{_str_tag}",)
    _PATHS[f"{_str_col}_CCY"] = (f"{_ATTRS}/{_str_tag}/@Ccy",)

_DECIMAL_COLS: tuple[str, ...] = ("TRAD_QTY", *_AMOUNTS, *_QUANTITIES)


class PriceReportReader(_BaseInstrumentsFileReader):
    """Reader for B3's end-of-day price report (BVBG.086.01).

    Downloads ``PR{yymmdd}.zip``, reads one row per ``<PricRpt>`` record of its ``PriceReport``
    message into a typed frame, validates it against ``PRICE_REPORT`` and stamps provenance.
    No persistence.

    Parameters
    ----------
    date_ref : datetime.date
        Trading session to read; the URL is built for this date.
    path_raw : pathlib.Path, optional
        Directory in which to **keep** the downloaded raw ``.zip`` (the datalake's bronze layer).
        ``None`` (default) uses a temporary directory removed on exit.
    cls_logger : LogEmitter, optional
        Injected log sink; defaults to a stdlib-backed :class:`LogEmitter`.
    cls_retry_policy : RetryPolicy, optional
        Injected retry/backoff schedule for the download; ``None`` uses the seam's own default.
    """

    str_source_key = "price_report"
    cls_contract = PRICE_REPORT
    dict_common_paths = {}  # noqa: RUF012 - never mutated; every column is a record-relative path
    dict_full_paths = _PATHS
    list_date_cols = ("TRAD_DT",)
    list_decimal_cols = _DECIMAL_COLS

    def build_url(self) -> str:
        """Return the ``PR{yymmdd}.zip`` download URL for :attr:`date_ref`.

        Returns
        -------
        str
            The Pesquisa por Pregão download URL for the session's price report.
        """
        return f"{PREGAO_DOWNLOAD_BASE}?filelist=PR{self.date_ref:%y%m%d}.zip"

    def read(self) -> pd.DataFrame:
        """Fetch the report and return its ``PricRpt`` records as one typed frame.

        Returns
        -------
        pd.DataFrame
            One row per ``PricRpt`` record, with provenance columns appended.

        Raises
        ------
        ContractError
            When the frame violates :attr:`cls_contract`.
        ValueError
            When the archive holds no XML member, a snapshot does not declare ``CreDtAndTm``, the
            chosen snapshot holds no ``PricRpt`` record, or its declared ``TtlNbOfMsg`` differs
            from the records parsed (an incomplete download).
        """
        str_url = self.build_url()
        with raw_workspace(self.path_raw) as path_dir:
            path_download = http_downloader.downloader_for(self._cls_retry_policy)(
                str_url, path_dest=path_dir / http_downloader.url_filename(str_url)
            )
            self._cls_logger.log_message(
                f"downloaded {self.str_source_key} from {str_url}", str_level="info"
            )
            path_xml = self._locate_xml(path_download, path_dir=path_dir)
            df_typed = read_xml(
                path_xml,
                cls_layout=XmlLayout(
                    str_row_tag=_ROW_TAG,
                    dict_paths=self.dict_paths,
                    str_declared_count_path=_DECLARED_COUNT_PATH,
                ),
                dict_dtypes=self.dict_dtypes,
                cls_contract=self.cls_contract,
                list_date_cols=self.list_all_date_cols,
                list_decimal_cols=self.list_decimal_cols,
            )
            if df_typed.empty:
                raise ValueError(f"{path_xml.name} holds no {_ROW_TAG} record")
            return stamp_provenance(
                df_typed,
                str_url=str_url,
                cls_contract=self.cls_contract,
                str_content_hash=hash_artifact(path_download),
                str_package_version=resolve_package_version(_DISTRIBUTION_NAME),
            )
