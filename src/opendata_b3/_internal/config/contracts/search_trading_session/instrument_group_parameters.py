"""Data contract — instrument group parameters (``PG{yymmdd}.zip``).

Source of truth: B3's ``ParametrosdeGruposdeInstrumentos-Atualizado.xlsx``
(sheet ``PARÂMETROS GRUPOS DE INSTRUMENT``),
confirmed against real ``PG`` files of five sessions between
2025-11-28 and 2026-12-07. The file is headerless: a header record ``01;dd/mm/aaaa`` followed by
``02;…`` body records.

Columns, in file order, after ``DATA`` (the header record's date, broadcast to every row):
``TIPO`` (fixed ``02``), the group, market, classification, the holding period, the
liquidity limit, the sub-portfolio, settlement and settlement-at-maturity terms, the
maturity interval bounds and the generic-model indicator.

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


INSTRUMENT_GROUP_PARAMETERS = FileContract(
    "Pesquisa por Pregão Instrument Group Parameters",
    "instrument_group_parameters",
    (
        "DATA",
        "TIPO",
        "ID_DO_GRUPO_DE_INSTRUMENTOS",
        "MERCADO",
        "NOME_DA_CLASSIFICACAO",
        "PRAZO_MINIMO_PARA_ENCERRAMENTO",
        "LIMITE_DE_LIQUIDEZ",
        "PRAZO_PARA_SUBCARTEIRA",
        "PRAZO_DE_LIQUIDACAO",
        "PRAZO_DE_LIQUIDACAO_NO_VENCIMENTO",
        "DATA_INICIAL_DO_INTERVALO_DE_VENCIMENTOS",
        "DATA_FINAL_DO_INTERVALO_DE_VENCIMENTOS",
        "INDICADOR_MODELO_GENERICO",
    ),
    (),
    bool_full_column=True,
)
