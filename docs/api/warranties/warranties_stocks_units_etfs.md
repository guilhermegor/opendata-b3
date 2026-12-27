---
nav: Limites de ações, units e ETFs
readme: |
  [`WarrantiesStocksUnitsEtfsReader`](https://guilhermegor.github.io/opendata-b3/api/warranties/warranties_stocks_units_etfs/) — os limites de aceitação em garantia de ações, units, ETFs, BDRs, FIIs, ADRs e debêntures, do mês atual e do anterior.
---

# **Garantias: limites de ações, units, ETFs e outros**

Leitura das planilhas de _limites do mês atual e do mês anterior_, linkadas na página _Limites de
renda variável e fixa_ da B3.

> **Veja também:** [Visão geral da seção](index.md)

---

!!! warning "Os meses vêm juntos"
    O retorno traz todos os meses do ZIP publicado (em 26/12/2026, o atual e o anterior). Somar `LIMITE_QUANTIDADE` sem filtrar
    `MES_REFERENCIA` conta o mesmo ativo uma vez por mês. Para ficar só com o mês mais recente
    publicado, que não é necessariamente o mês corrente:

    ```python
    from opendata_b3.warranties import WarrantiesStocksUnitsEtfsReader

    df = WarrantiesStocksUnitsEtfsReader().read()
    df = df[df["MES_REFERENCIA"] == df["MES_REFERENCIA"].max()]
    ```

## Escopo

O nome fala em ações, units e ETFs, mas o _reader_ lê **as três abas**, identificadas em
`PLANILHA`:

| `PLANILHA` | Conteúdo | Novembro/2026 | Dezembro/2026 |
|------------|----------|---------------|---------------|
| `Ações, BDRs, ETFs, FIIs e Units` | ações, BDRs, ETFs, FIIs e units | 1194 | 1214 |
| `ADR` | ADRs e ações dos EUA | 26 | 26 |
| `DEB` | debêntures | 101 | 103 |

As linhas foram contadas no arquivo baixado em 26/12/2026.

## O que é o limite

`LIMITE_QUANTIDADE` é uma **quantidade de ativos**, não um valor em dinheiro, e não traz deságio.
Segundo o
[Manual de Administração de Risco da Câmara B3](https://www.b3.com.br/data/files/DE/26/91/B4/A6A8C910F37907C9AC094EA8/Manual%20de%20Administracao%20de%20Risco%20da%20Camara%20B3.pdf)
(versão de 23/02/2026), seção 6.3.4:

- o limite se aplica **a cada participante**, identificado por CNPJ, CPF ou código CVM, junto com
  os participantes do mesmo conglomerado financeiro ou que atuem em conjunto, independentemente da
  finalidade da garantia;
- a lista e os limites são divulgados no segundo dia útil de cada mês;
- uma ampliação vale a partir da divulgação; uma redução, a partir de data que a B3 define caso a
  caso.

## Fonte e layout

A página é HTML estático; o _reader_ acha o link pelo texto e falha se ele faltar ou houver dois.
Não foi achado documento de layout; o contrato é o **layout inferido do arquivo baixado em
26/12/2026**. Nenhuma planilha tem data: `MES_REFERENCIA` vem do **nome do arquivo**
(`…_Dezembro_2026.xlsx`). A leitura falha com `ContractError` se o ZIP trouxer uma planilha que não seja `.xlsx`,
se o nome tiver outro formato, se um
mês se repetir, se faltar ou sobrar uma aba, se faltar uma coluna ou se um limite não for um número
inteiro. Uma coluna nova aparece como texto.

Para guardar a página e o ZIP brutos (camada _bronze_), passe `path_raw`. Os nomes começam com
`warranties_stocks_units_etfs_` e uma nova leitura substitui os arquivos: use um diretório
por coleta, porque a B3 não publica os retratos anteriores.

## Colunas

| Coluna | Tipo | Origem |
|--------|------|--------|
| `CODIGO` | `str` | Código (na aba `ADR`, como `PETR4 BZ`) |
| `ISIN` | `str` | ISIN |
| `LIMITE_QUANTIDADE` | `int64` | Limite (quantidade) |
| `PLANILHA` | `str` | nome da aba |
| `MES_REFERENCIA` | `date` | primeiro dia do mês, do nome do arquivo |

A proveniência acrescenta `url`, `updated_at`, `source_key`, `package_version`,
`ingestion_run_id` e `content_hash`.

Em 26/12/2026, `CODIGO` e `ISIN` não se repetiam dentro de um mês. Os ISINs da aba `ADR` também
estão nos [títulos internacionais](warranties_international_securities.md).

Em relação ao módulo antigo do `stpstone`, que juntava os dois meses sem uma coluna de mês,
`MES_REFERENCIA` é nova e `NOME_PLANILHA` passa a se chamar `PLANILHA`.
