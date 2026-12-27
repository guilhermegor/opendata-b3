---
nav: Detalhe de ISIN
nav_order: 7
---

# **Detalhe de ISIN**

Leitura do cadastro de um título pelo ISIN, do endpoint `isinProxy/IsinCall/GetDetail` da B3.

> **Veja também:** [Visão geral da seção](index.md) · [Uso](../../usage.md)

---

## Descrição

`B3IsinDetailReader` recebe uma lista de ISINs e devolve **uma linha por ISIN**, na ordem pedida, com todos os campos que a B3 responde. Há uma requisição por ISIN: o endpoint não tem lista nem paginação.

Antes de qualquer requisição, cada ISIN precisa ter 12 caracteres maiúsculos e o dígito verificador correto (ISO 6166); uma _string_ solta ou uma lista vazia levantam `ValueError`. Um ISIN repetido é buscado duas vezes e gera duas linhas.

A leitura inteira falha com `ValueError` se a B3 não conhecer um ISIN (ela responde HTTP 200 com corpo vazio), se responder por outro ISIN ou se faltar um campo que todo título traz.

---

## Colunas

Os nomes são as chaves do JSON da B3 em `UPPER_SNAKE`; um objeto aninhado prefixa as suas chaves (`sigla.categoria.codigo` vira `SIGLA_CATEGORIA_CODIGO`). A B3 **não documenta** este endpoint: o significado dos campos e dos códigos abaixo é só o que o nome diz, e os códigos (`PROTECAO`, `GARANTIA`, `LASTRO` etc.) vêm como a B3 os envia.

Todas as colunas existem em qualquer leitura. Um campo que não se aplica ao título é nulo, assim como um texto vazio (o CNPJ de um índice) e a data `31/12/9999` ("sem data" na B3). Uma chave que a B3 venha a acrescentar aparece como mais uma coluna `str`.

As datas chegam em milissegundos (meia-noite em São Paulo) e viram `date` nesse fuso. Os valores `Decimal` são lidos do texto do JSON, nunca de um `float`.

### Presentes em todos os títulos medidos

| Coluna | Tipo |
|--------|------|
| `ISIN`, `CFI`, `FISN`, `MOEDA`, `FORMA`, `DESCRICAO_PT`, `DESCRICAO_EN` | `str` |
| `EMISSOR_ID`, `EMISSOR_CODIGO`, `EMISSOR_DESCRICAO_RAZAO_SOCIAL`, `EMISSOR_NOME_RESUMIDO`, `EMISSOR_CNPJ` | `str` |
| `SIGLA_CODIGO`, `SIGLA_DESCRICAO_PT`, `SIGLA_DESCRICAO_EN` | `str` |
| `SIGLA_CATEGORIA_CODIGO`, `SIGLA_CATEGORIA_DESCRICAO_PT`, `SIGLA_CATEGORIA_DESCRICAO_EN` | `str` |
| `ESPECIE_CODIGO`, `ESPECIE_DESCRICAO_PT`, `ESPECIE_DESCRICAO_EN` | `str` |
| `EMISSOR_SITUACAO_ATIVA`, `SITUACAO_ATIVA`, `PATROCINADO` | `boolean` |

### Dependem do título

| Coluna | Tipo | Onde apareceu |
|--------|------|---------------|
| `VALOR_NOMINAL` | `Decimal` | ações, títulos de dívida, parte das opções e futuros |
| `DATA_EMISSAO`, `DATA_VENCIMENTO` | `date` | dívida, opções, futuros, estratégias, termo, swap, cotas e direitos |
| `TIPO_EMISSAO` | `str` | ações e dívida |
| `TAXA_JUROS` | `Decimal` | ações e dívida |
| `PROTECAO` | `str` | ações, opções, futuros e estratégias |
| `INDEXADOR_CODIGO`, `INDEXADOR_DESCRICAO`, `GARANTIA`, `FREQUENCIA`, `TIPO_JUROS`, `TIPO_VENCIMENTO` | `str` | títulos públicos, debêntures, CRI e CRA |
| `PERCENTUAL_INDEXADOR` | `Decimal` | títulos públicos, debêntures e CRA |
| `CODIGO_SELIC` | `str` | títulos públicos (LFT, LTN, NTN) |
| `EMISSAO`, `SERIE` | `str` | debêntures, CRI e CRA |
| `DATA_PRIMEIRO_PAGAMENTO_JUROS` | `date` | debêntures, CRI e CRA |
| `PRECO_EXERCICIO` | `Decimal` | opções |
| `ESTILO_OPCAO` | `str` | opções |
| `ENTREGA`, `ATIVO_OBJETO`, `MERCADO`, `SERIE_OPCAO` | `str` | opções, futuros e estratégias |
| `PRAZO_EXERCICIO` | `str` | bônus de subscrição |
| `TIPO_ATIVO_SUBSCRICAO` | `str` | direitos de subscrição |
| `COMBINACAO_INSTRUMENTO` | `str` | units |
| `LASTRO` | `str` | BDR |
| `TIPO_FUNDO`, `TIPO_FUNDO_FUNDO`, `TIPO_CONDOMINIO`, `TIPO_INVESTIDOR`, `POLITICA_DISTRIBUICAO`, `POLITICA_INVESTIMENTO` | `str` | cotas de fundos |
| `TIPO_INSTRUMENTO`, `COMPOSICAO_CARTEIRA`, `PARTICIPACAO_ATIVOS`, `RETORNO` | `str` | índices |

A coluna "Onde apareceu" resume uma medição de 2026-12-26 com 815 ISINs respondidos, tirados do cadastro de instrumentos da B3; não é uma regra publicada.

## Cobertura

Na mesma medição, **nenhum ISIN estrangeiro** (`US`, `DE`, `FR`, `MX`, `NL`, `KY`) foi respondido, mesmo os presentes no cadastro de instrumentos. O recibo brasileiro (BDR) de uma empresa estrangeira tem ISIN `BR` e é respondido.

---

## Exemplos

```python
from opendata_b3.market_data import B3IsinDetailReader

df = B3IsinDetailReader(isins=["BRPETRACNPR6", "BRSTNCNTB4F7"]).read()
print(df[["ISIN", "SIGLA_CATEGORIA_CODIGO", "EMISSOR_CNPJ", "VALOR_NOMINAL", "DATA_VENCIMENTO"]])
```

```text
           ISIN SIGLA_CATEGORIA_CODIGO    EMISSOR_CNPJ VALOR_NOMINAL DATA_VENCIMENTO
0  BRPETRACNPR6                      E  33000167000101             0             NaT
1  BRSTNCNTB4F7                      D  00394460040950         29.56      2028-02-15
```

## Artefato bruto — `path_raw`

Com `path_raw`, cada resposta fica em `b3_isin_detail_<ISIN>.json`; a segunda busca do mesmo ISIN numa leitura grava `b3_isin_detail_<ISIN>+1.json`.
