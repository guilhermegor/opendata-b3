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

A raiz `opendata_b3` exporta apenas `__version__`.

## Adicionando novos módulos

Coloque os novos módulos na macro-seção correspondente, em `src/opendata_b3/<secao>/`, e exporte o
símbolo público em `src/opendata_b3/<secao>/__init__.py`. Siga a convenção de uma classe por
arquivo: funções utilitárias sem estado compartilhado ficam no nível do módulo, e não dentro de uma
classe.

## Convenções

| Convenção | Regra |
|-----------|-------|
| Type hints | Obrigatórias em todas as funções públicas, inclusive o retorno `-> None` |
| Docstrings | Estilo NumPy; explique o *porquê*, não o *quê* |
| Nomes de variáveis | Com prefixo de tipo (`str_`, `list_`, `cls_`, `dict_`, …) |
| Testes | `pytest`; funções simples com fixtures; nome no formato `test_<unit>_<scenario>_<expected>` |
