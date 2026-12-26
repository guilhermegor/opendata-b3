"""Data contract — debenture register (*Características de Debêntures*, CSV export).

B3 publishes no layout document: the layout is inferred from the live export, captured on
2026-12-26. Its header is ``Código``, ``Emissor``, ``Agente Fiduciário``, ``N° da Emissão``,
``N° da série``, ``Volume Emissão``, ``Remuneração``, ``Data de Emissão``,
``Data de Vencimento``, ``Destinação do recurso (Lei 12.431)`` and ``ISIN``. Names are the labels
in UPPER_SNAKE, accents stripped. A **full-column** contract.

The served ``N°`` is the degree sign (U+00B0, cp1252 ``0xB0``), so the names are ``N_DA_EMISSAO``
and ``N_DA_SERIE``. The sample in issue #387 spells it with the masculine ordinal (U+00BA); the
contract follows the served bytes, and a switch to the ordinal fails the read.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DEBENTURES_CHARACTERISTICS = FileContract(
    "Debentures characteristics",
    "debentures_characteristics",
    (
        "CODIGO",
        "EMISSOR",
        "AGENTE_FIDUCIARIO",
        "N_DA_EMISSAO",
        "N_DA_SERIE",
        "VOLUME_EMISSAO",
        "REMUNERACAO",
        "DATA_DE_EMISSAO",
        "DATA_DE_VENCIMENTO",
        "DESTINACAO_DO_RECURSO_LEI_12_431",
        "ISIN",
    ),
    (),
    bool_full_column=True,
)
