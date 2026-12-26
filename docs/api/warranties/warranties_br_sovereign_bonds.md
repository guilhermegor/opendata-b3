---
nav: Títulos públicos federais
readme: |
  [`WarrantiesBrSovereignBondsReader`](https://guilhermegor.github.io/opendata-b3/api/warranties/warranties_br_sovereign_bonds/) — os títulos públicos federais aceitos em garantia (`Títulos Públicos Federais`), com o layout inferido do conteúdo real.
---

# **Garantias: títulos públicos federais**

Leitura da aba _Títulos Públicos Federais_ da planilha linkada na página _Garantias aceitas_ da B3:
os títulos públicos que a câmara aceita em garantia.

> **Veja também:** [Visão geral da seção](index.md)

---

## Descrição

`WarrantiesBrSovereignBondsReader` devolve **uma linha por entrada da lista**. A página é HTML
estático: o _reader_ acha o link _Títulos Nacionais e Títulos soberanos Internacionais para depósito
em garantia_, baixa o ZIP, lê a aba e valida o cabeçalho. Não usa navegador _headless_.

**Layout.** A B3 não publica documento de layout para essa planilha; o contrato é o **layout
inferido do conteúdo real** (capturado em 10/12/2026, com 223 linhas). Se uma dessas
colunas sumir ou mudar de nome, a leitura falha com `ContractError`. Uma coluna nova não quebra a
leitura: aparece como texto, com o rótulo da B3 em `UPPER_SNAKE`.

**Retrato do momento.** A lista não tem data de referência, nem na página nem na planilha. O
_reader_ não recebe `date_ref` e não há histórico: cada leitura traz a lista de hoje. O `updated_at`
é o instante da coleta, a `url` é o endereço do ZIP e o `content_hash` identifica o arquivo lido,
o que permite distinguir um retrato do outro. A lista também guarda títulos já vencidos.

**Limpeza.** A planilha é mantida à mão. O _reader_ remove tabulações, quebras de linha e espaços
das pontas, e lê juntas as datas do Excel e as datas `dd/mm/yyyy` escritas como texto. Ele **nunca
descarta nem funde linhas**: a lista repete `ID` e `ISIN`, com grafias diferentes de `Ativo` ou
`Identificador da Garantia`, e cada repetição é uma entrada da própria B3.

## Colunas

Os nomes são os rótulos do cabeçalho da planilha, em `UPPER_SNAKE`. Os identificadores são texto,
não números: preservam o valor exato da fonte, e nenhuma coluna é um valor monetário.

| Coluna | Tipo | Rótulo da B3 |
|--------|------|--------------|
| `ID` | `str` | ID: identificador do instrumento |
| `ATIVO` | `str` | Ativo: nome do título (ex.: `Tesouro Selic 2027`) |
| `ISIN` | `str` | ISIN |
| `SUB_TIPO` | `str` | Sub Tipo: `LTN`, `NTN-F`, `NTN-B`, `NTN-C` ou `LFT` |
| `IDENTIFICADOR_DA_GARANTIA` | `str` | Identificador da Garantia |
| `VENCIMENTO` | `date` | Vencimento |

A proveniência acrescenta `url`, `updated_at`, `source_key`, `package_version`,
`ingestion_run_id` e `content_hash`.

Em relação ao módulo antigo do `stpstone`, `SUBTIPO` virou `SUB_TIPO` e
`IDENTIFICADOR_GARANTIA` virou `IDENTIFICADOR_DA_GARANTIA`, para seguir os rótulos da B3. As colunas
`NOME_PLANILHA`, `NOME_PASTA_TRABALHO` e `URL_HREF` deixaram de existir: o nome da planilha é fixo,
e o endereço do ZIP está em `url`.

## Exemplo

```python
from opendata_b3.warranties import WarrantiesBrSovereignBondsReader

df = WarrantiesBrSovereignBondsReader().read()
print(df[["ATIVO", "SUB_TIPO", "VENCIMENTO"]].head())
```

Para guardar a página e o ZIP brutos (camada _bronze_), passe `path_raw`. Os nomes começam com
`warranties_br_sovereign_bonds_` e uma nova leitura substitui os arquivos: use um diretório por
coleta, porque a B3 não publica os retratos anteriores.

```python
from pathlib import Path

df = WarrantiesBrSovereignBondsReader(path_raw=Path("bronze/warranties/2026-12-26")).read()
```
