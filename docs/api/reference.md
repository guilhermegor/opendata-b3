# **Referência**

Convenções que valem para toda a interface pública desta biblioteca. Os _readers_ em si estão
documentados, um por página, nas macro-seções da [Referência da API](index.md).

> **Veja também:** [Uso](../usage.md)

---

## Importando

Cada _reader_ é importado da sua macro-seção, e só dela:

```python
from opendata_b3.daily_bulletin import BdiBtbLendingOpenPositionsReader
```

A raiz `opendata_b3` exporta apenas `__version__`. Os tipos dos parâmetros de configuração dos
_readers_ (`cls_retry_policy` e `cls_logger`) vêm de [`opendata_b3.config`](config.md).

## Adicionando novos módulos

Coloque os novos módulos na macro-seção correspondente, em `src/opendata_b3/<secao>/`. Não há lista
para editar: o `__init__.py` da seção descobre os _readers_ pelos módulos no disco (toda classe
pública `*Reader` definida num módulo sem `_` no nome), e o contrato de colunas é descoberto do
mesmo jeito. O README e o `mkdocs.yml` também não se editam à mão: a página do _reader_ em
`docs/api/<secao>/<modulo>.md` declara no cabeçalho (`nav:`, `readme:`) o que aparece nas tabelas, e
`python bin/generate_reader_tables.py` as regenera (o CI falha se estiverem desatualizadas). Siga a
convenção de uma classe por arquivo: funções utilitárias sem estado compartilhado ficam no nível do
módulo, e não dentro de uma classe.

## Convenções

| Convenção | Regra |
|-----------|-------|
| Type hints | Obrigatórias em todas as funções públicas, inclusive o retorno `-> None` |
| Docstrings | Estilo NumPy; explique o *porquê*, não o *quê* |
| Nomes de variáveis | Com prefixo de tipo (`str_`, `list_`, `cls_`, `dict_`, …) |
| Testes | `pytest`; funções simples com fixtures; nome no formato `test_<unit>_<scenario>_<expected>` |
