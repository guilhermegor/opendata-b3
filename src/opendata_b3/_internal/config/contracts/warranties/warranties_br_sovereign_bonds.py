"""Data contract — Brazilian sovereign bonds accepted as clearing collateral (garantias).

Source: the worksheet ``Títulos Públicos Federais`` of ``Códigos de Identificação de Títulos
Nacionais e Internacionais.xlsx``, a ZIP linked from B3's page *Garantias aceitas* (Clearing >
Administração de riscos > Garantias). B3 publishes **no layout document** for it: the contract
is the layout inferred from the live payload on 2026-12-10 (223 rows), whose header is, in order,
``ID``, ``Ativo``, ``ISIN``, ``Sub Tipo``, ``Identificador da Garantia`` and ``Vencimento``.

The names below are the worksheet's own header labels, because the contract validates the sheet
**as read**; the reader renames them to ``UPPER_SNAKE`` after validation. A **full-column**
contract: the header is complete, and a
column B3 adds later flows through the read as text.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


WARRANTIES_BR_SOVEREIGN_BONDS = FileContract(
    "Warranties - Brazilian sovereign bonds",
    "warranties_br_sovereign_bonds",
    (
        "ID",
        "Ativo",
        "ISIN",
        "Sub Tipo",
        "Identificador da Garantia",
        "Vencimento",
    ),
    (),
    bool_full_column=True,
)
