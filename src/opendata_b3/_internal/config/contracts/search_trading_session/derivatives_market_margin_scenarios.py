"""Data contract — margin scenarios for liquid assets (``CN{yymmdd}.zip``, ``CENLIQWEB.txt``).

Source of truth: B3's ``CenariosdeMargemparaAtivosLiquidos-Atualizado.xlsx`` (sheet
``CENÁRIOS MARGEM ATIVOS LIQUIDOS``; glossary PDF v1.1, 05/10/2023), confirmed against a real
``CN261207`` file (136,458 body records). The file is headerless: a 3-field header record
``01;aaaammdd;CENLIQWEB.TXT`` followed by 9-field ``02`` records.

Columns after ``DATA`` (the header date): ``TIPO_DE_REGISTRO`` (fixed ``02``), ``NOME_DO_FPR`` (15
characters, space padded in the file, stripped here), ``VERTICE_CODIGO_DA_DISTRIBUICAO``,
``ID_DO_CENARIO`` (9998 neutral, 9999 up, 10000 down), ``VALOR`` (layout 17.4: signed 17-digit
integer, four decimals), ``FATOR_CENARIO_OPCAO_COM_AJUSTE``,
``CHOQUE_CENARIO_MAIS_OPCAO_COM_AJUSTE``, ``CHOQUE_CENARIO_MENOS_OPCAO_COM_AJUSTE`` (all fixed at
zero by the layout) and ``TIPO_DE_CHOQUE`` (``A`` additive, ``M`` multiplicative).

This is a **full-column** contract: the layout publishes the complete field list.
"""

from __future__ import annotations

from opendata_b3._internal.utils.tabular_reader import FileContract


DERIVATIVES_MARKET_MARGIN_SCENARIOS = FileContract(
    "Pesquisa por Pregão Derivatives Market Margin Scenarios",
    "derivatives_market_margin_scenarios",
    (
        "DATA",
        "TIPO_DE_REGISTRO",
        "NOME_DO_FPR",
        "VERTICE_CODIGO_DA_DISTRIBUICAO",
        "ID_DO_CENARIO",
        "VALOR",
        "FATOR_CENARIO_OPCAO_COM_AJUSTE",
        "CHOQUE_CENARIO_MAIS_OPCAO_COM_AJUSTE",
        "CHOQUE_CENARIO_MENOS_OPCAO_COM_AJUSTE",
        "TIPO_DE_CHOQUE",
    ),
    (),
    bool_full_column=True,
)
