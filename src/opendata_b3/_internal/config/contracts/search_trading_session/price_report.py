"""Data contract — price report (``PR{yymmdd}.zip``, BVBG.086.01).

B3's ``PR{yymmdd}.zip`` is a ZIP inside a ZIP holding one BVBG.086.01 ``PriceReport`` XML
(``bvmf.217.01`` v1.1, *Catálogo de Mensagens e Arquivos — Preços e Índices* v1.3, 07/10/2021).
Each ``<PricRpt>`` record is one instrument's end-of-day trading summary: the trade date, the
instrument identification, the trade details (``TradDtls``) and the price/volume attributes
(``FinInstrmAttrbts``). The reader returns one row per record.

Columns come from the catalog's field table for ``BVBG.086.01`` (items 1.0 to 5.32), tag by tag.
Every amount (``…CurrencyAnd…DecimalAmount``) is mapped together with its ``Ccy`` attribute as a
companion ``<COL>_CCY`` column.

Checked against a real ``PR261207.zip`` (50,616 ``PricRpt`` in its latest snapshot): every element
and attribute of the file is in the catalog, none declared by the catalog is missing from it, the
element order is the catalog's, and no value has more decimals than its catalog type allows. The
only attribute anywhere is ``Ccy``, on exactly the 22 amounts. No column is null for the whole
frame.

This is a **subset** contract (``bool_full_column=False``): it requires the five items that are
``[1..1]`` in the catalog — trade date, ticker, security id, its type and the listing market. Every
price and quantity is ``[0..1]`` (most are rule R2: sent only when the instrument has it), so it
flows through as a typed column that is null on the records that omit it.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


PRICE_REPORT = FileContract(
    "Pesquisa por Pregão Price Report",
    "price_report",
    (
        "TRAD_DT",
        "TCKR_SYMB",
        "OTHR_ID",
        "OTHR_ID_TP",
        "MKT_IDR_CD",
    ),
    (),
)
