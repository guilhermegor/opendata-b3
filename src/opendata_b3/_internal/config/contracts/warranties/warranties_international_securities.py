"""Data contract — international securities accepted as clearing collateral (garantias).

Source: the worksheet ``Títulos Internacionais`` of ``Códigos de Identificação de Títulos
Nacionais e Internacionais.xlsx``, in the ZIP linked from B3's page *Garantias aceitas*. No layout
document was found: the contract is the layout inferred from the file downloaded on 2026-12-26
(379 rows). The names are the worksheet's own header labels, because the sheet is validated **as
read**; the reader renames them afterwards. A **full-column** contract: a column B3 adds later
flows through the read as text.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


WARRANTIES_INTERNATIONAL_SECURITIES = FileContract(
    "Warranties - International securities",
    "warranties_international_securities",
    (
        "Identificador do Instrumento",
        "Tipo TituloInternacional",
        "Código Titulo",
        "ISIN",
        "Cusip",
        "Data de Vencimento",
        "Próximo Pagamento de Coupon",
    ),
    (),
    bool_full_column=True,
)
