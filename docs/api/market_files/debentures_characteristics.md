---
nav: Características de Debêntures
nav_order: 3
---

# **Características de Debêntures**

Leitura do registro de debêntures da B3: a seção _Características de Debêntures_ da página
_Debêntures > Histórico de negócios, segmento balcão_, o mesmo CSV do botão `Exportar CSV`.

> **Veja também:** [Visão geral da seção](index.md)

---

## Descrição

`DebenturesCharacteristicsReader` devolve **o registro inteiro, uma linha por debênture** (3.846 em
26/12/2026). É o cadastro, não os negócios do dia: para os negócios no Puma, use
`BdiDebenturesBusinessReader`.

A B3 não publica documento de layout: ele é **inferido do arquivo servido**. O endereço é um `GET`
sem parâmetros, `featuresDebenturesProxy/DebenturesCall/GetDownload`, que responde o CSV em base64
(cp1252, `;`, CRLF; só a linha de cabeçalho termina em `;`). A leitura falha com `ContractError`
se o corpo não for esse ou vier cortado, se uma linha tiver outra quantidade de campos ou campo entre
aspas, ou se uma coluna sumir. Uma
coluna nova não quebra a leitura e chega como texto. O arquivo não tem data de referência; o
`updated_at` da proveniência é o momento da coleta.

## Colunas

Os nomes são os rótulos do cabeçalho, em `UPPER_SNAKE` e sem acentos. Campo vazio vira ausente.

| Coluna | Tipo | Rótulo da B3 |
|--------|------|--------------|
| `CODIGO` | `str` | Código |
| `EMISSOR` | `str` | Emissor |
| `AGENTE_FIDUCIARIO` | `str` | Agente Fiduciário |
| `N_DA_EMISSAO` | `str` | N° da Emissão (mantém zeros à esquerda, ex.: `0002`) |
| `N_DA_SERIE` | `str` | N° da série (número ou `ÚNICA`) |
| `VOLUME_EMISSAO` | `Decimal` | Volume Emissão |
| `REMUNERACAO` | `str` | Remuneração: texto livre, como servido (ex.: `" 100% DI +6,50%"`, com o espaço inicial) |
| `DATA_DE_EMISSAO` | `date` | Data de Emissão |
| `DATA_DE_VENCIMENTO` | `date` | Data de Vencimento (`01/01/9999` é mantido) |
| `DESTINACAO_DO_RECURSO_LEI_12_431` | `str` | Destinação do recurso (Lei 12.431): `Sim` ou `Não` |
| `ISIN` | `str` | ISIN |

O arquivo servido escreve `N°` com o sinal de grau (U+00B0). O exemplo da
[issue #387](https://github.com/guilhermegor/opendata-b3/issues/387) traz `Nº`, com o ordinal
(U+00BA); o contrato segue o arquivo servido, e uma troca para o ordinal faz a leitura falhar.

## Exemplo

```python
from opendata_b3.market_files import DebenturesCharacteristicsReader

df = DebenturesCharacteristicsReader().read()
print(df[["CODIGO", "ISIN", "EMISSOR", "DATA_DE_VENCIMENTO"]].head())
```
