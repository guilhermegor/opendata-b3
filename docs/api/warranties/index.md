# **Garantias**

A seção `opendata_b3.warranties` lê as listas de ativos que a câmara de _clearing_ da B3 aceita em
garantia, publicadas na página _Garantias aceitas_ (Compensação e liquidação > _Clearing_ >
Administração de riscos > Garantias): os **títulos públicos federais**, os **títulos
internacionais** e os **limites de aceitação** de ações, units, ETFs e outros ativos.

> **Veja também:** [Visão geral da API](../index.md) · [Uso](../../usage.md) · [Exemplos](../../examples.md)

---

## Como a seção lê a fonte

As páginas são HTML estático. Os títulos estão num arquivo ZIP linkado, com uma planilha de duas
abas: os títulos públicos federais e os títulos internacionais. Tudo isso se lê com HTTP simples,
**sem navegador _headless_** e sem o extra opcional `scraping`. O _reader_ acha o link pelo texto
(_Títulos Nacionais e Títulos soberanos Internacionais para depósito em garantia_), não por XPath.

A B3 não publica documento de layout dessa planilha. O contrato é o **layout inferido do
conteúdo real**: a leitura falha com `ContractError` se faltar uma coluna, e uma coluna nova é mantida
como texto.

As listas de títulos são o retrato **do momento**: nem a página nem a planilha trazem data, então
os _readers_ desta seção não recebem `date_ref` e não há histórico. O `updated_at` da proveniência
é o instante da coleta, e o `content_hash` identifica o ZIP lido.

## Padrões implementados

- **[Títulos públicos federais](warranties_br_sovereign_bonds.md)** —
  `WarrantiesBrSovereignBondsReader`.
- **[Títulos internacionais](warranties_international_securities.md)** —
  `WarrantiesInternationalSecuritiesReader`.
- **[Limites de ações, units e ETFs](warranties_stocks_units_etfs.md)** —
  `WarrantiesStocksUnitsEtfsReader`: mês atual e anterior, com o mês no nome do arquivo.

---

## Artefato bruto — `path_raw`

Cada _reader_ grava, com o seu `source_key` no início do nome:

- `<source_key>_page.html`, a página;
- `<source_key>_<nome da B3>.zip`, o ZIP;
- `<source_key>_workbook/`, a pasta com as planilhas extraídas.

_Readers_ diferentes podem usar o mesmo diretório. Uma nova leitura do mesmo _reader_ substitui os
arquivos de mesmo nome. A B3 não publica os retratos anteriores: para guardar o histórico, use um
diretório por coleta. Planilhas antigas com outro nome ficam na pasta, mas não são lidas.
