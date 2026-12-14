# **opendata-b3**

<p align="center"><img src="assets/hero.jpg" width="600" style="border-radius: 15px;" alt="Painel de cotações em LED de uma bolsa de valores, com números verdes e vermelhos sobre fundo escuro"></p>

Biblioteca Python simples e eficiente para acessar os conjuntos de dados públicos da B3 (a bolsa
brasileira). Cada _reader_ transforma um pregão em um `pandas.DataFrame` tipado, validado por
contrato e com proveniência — valores monetários como `Decimal` exato, nunca um `float` com perda.

---

## Conteúdo

| Seção | Descrição |
|-------|-----------|
| [Uso](usage.md) | Instalação, importação e as garantias de cada _reader_ |
| [Exemplos](examples.md) | Receitas prontas, orientadas a tarefas |
| [Referência da API](api/index.md) | Cada _reader_ e símbolo público |

---

## Início rápido

```bash
pip install opendata-b3
```

```python
from datetime import date
from opendata_b3.daily_bulletin import BdiBtbLendingOpenPositionsReader

df = BdiBtbLendingOpenPositionsReader(date(2025, 1, 2)).read()
```

---

Parte da família `opendata-*`. Gerado a partir do template **lib-minimal** via
[BlueprintX](https://github.com/guilhermegor/BlueprintX).

---

Imagem de capa: [Pixabay no Pexels](https://www.pexels.com/pt-br/foto/conselho-da-bolsa-de-valores-210607/).
