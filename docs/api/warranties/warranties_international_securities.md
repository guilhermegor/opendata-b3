---
nav: Títulos internacionais
readme: |
  [`WarrantiesInternationalSecuritiesReader`](https://guilhermegor.github.io/opendata-b3/api/warranties/warranties_international_securities/) — os títulos internacionais aceitos em garantia (`Títulos Internacionais`), com ADRs e ações dos EUA.
---

# **Garantias: títulos internacionais**

Leitura da aba _Títulos Internacionais_ da planilha linkada na página _Garantias aceitas_ da B3, o
mesmo ZIP dos [títulos públicos federais](warranties_br_sovereign_bonds.md).

> **Veja também:** [Visão geral da seção](index.md)

---

## Descrição

`WarrantiesInternationalSecuritiesReader` devolve **uma linha por linha da aba**, sem descartar
nada. O _reader_ acha o link pelo texto, baixa o ZIP e valida o cabeçalho. Se o link faltar ou
houver dois, a leitura falha.

**Layout.** Não foi achado documento de layout da B3; o contrato é o **layout inferido do arquivo
baixado em 26/12/2026** (379 linhas). Se uma dessas colunas sumir ou mudar de nome, a leitura falha
com `ContractError`. Uma coluna nova aparece como texto, com o rótulo da B3 em `UPPER_SNAKE`.

**Cuidados** (medidos no arquivo de 26/12/2026):

- A lista **não tem só títulos de dívida**: há também ADRs e ações dos EUA, sem vencimento nem
  cupom (26 linhas sem vencimento, 107 sem próximo cupom).
- `CODIGO_TITULO` **não é chave**: 289 valores distintos em 379 linhas.
- Há vencimentos e próximos pagamentos de cupom **já passados**.
- Algumas células de data trazem um horário; o _reader_ fica só com a data.
- `CUSIP` e `ISIN` são texto e mantêm os zeros à esquerda.

A lista é o retrato **do momento**: não há data de referência, `date_ref` nem histórico.

Para guardar a página e o ZIP brutos (camada _bronze_), passe `path_raw`. Os nomes começam com
`warranties_international_securities_` e uma nova leitura substitui os arquivos: use um diretório
por coleta, porque a B3 não publica os retratos anteriores.

## Colunas

| Coluna | Tipo | Rótulo da B3 |
|--------|------|--------------|
| `IDENTIFICADOR_DO_INSTRUMENTO` | `str` | Identificador do Instrumento |
| `TIPO_TITULO_INTERNACIONAL` | `str` | Tipo TituloInternacional |
| `CODIGO_TITULO` | `str` | Código Titulo |
| `ISIN` | `str` | ISIN |
| `CUSIP` | `str` | Cusip |
| `DATA_DE_VENCIMENTO` | `date` | Data de Vencimento |
| `PROXIMO_PAGAMENTO_DE_COUPON` | `date` | Próximo Pagamento de Coupon |

A proveniência acrescenta `url`, `updated_at`, `source_key`, `package_version`,
`ingestion_run_id` e `content_hash`.

Em relação ao módulo antigo do `stpstone`, `ID`, `TIPO_TITULO`, `DATA_VENCIMENTO` e
`PROXIMO_PAGAMENTO_CUPOM` passam a seguir os rótulos da B3.

## Exemplo

```python
from opendata_b3.warranties import WarrantiesInternationalSecuritiesReader

df = WarrantiesInternationalSecuritiesReader().read()
df_bonds = df[df["DATA_DE_VENCIMENTO"].notna()]
```
