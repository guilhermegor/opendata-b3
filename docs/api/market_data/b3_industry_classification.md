---
nav: Classificação setorial
nav_order: 5
---

# **Classificação setorial**

Leitura da classificação setorial da B3, do endpoint `listedCompaniesProxy/CompanyCall/GetIndustryClassification`.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

> **Dados cadastrais da CVM:** o cadastro de companhias abertas vive no `opendata-cvm` (`cad_cia_aberta`). Una os dois conjuntos por `CODE_CVM` ↔ `CD_CVM` em vez de duplicar o cadastro aqui.

---

## Descrição

`B3IndustryClassificationReader` achata a árvore setor → subsetor → segmento em **uma linha por segmento**. É uma tabela de referência, de uma única chamada e sem paginação. Os rótulos casam com a coluna `SEGMENT` de [Empresas listadas](b3_listed_companies.md).

| Coluna | Tipo | Observação |
|--------|------|-----------|
| `SECTOR` | `str` | Setor econômico. |
| `DESCRIBLE` | `str` | Subsetor. A grafia `DESCRIBLE` é a da fonte e não é corrigida. |
| `SEGMENT` | `str` | Segmento. |

---

## Exemplos

```python
from opendata_b3.market_data import B3IndustryClassificationReader

df = B3IndustryClassificationReader().read()
```
