# **Configuração dos _readers_**

`opendata_b3.config` publica os tipos de dois parâmetros dos _readers_: quantas vezes
repetir um download que falhou (`cls_retry_policy`) e para onde vão as mensagens (`cls_logger`).
Todo _reader_ aceita os dois parâmetros.

> **Veja também:** [Uso](../usage.md#tentativas-de-download-e-log)

---

## `RetryPolicy`

Imutável. Um valor inválido levanta `ValueError` na construção.

| Campo | Padrão | Significado |
|-------|--------|-------------|
| `int_max_attempts` | `3` | Total de tentativas, contando a primeira |
| `float_base_wait_s` | `2.0` | Espera antes da segunda tentativa, em segundos |
| `float_factor` | `2.0` | Fator de crescimento, só na estratégia `"exponential"` |
| `str_strategy` | `"exponential"` | `"exponential"`, `"linear"` ou `"constant"` |
| `float_max_wait_s` | `None` | Teto de cada espera, em segundos; `None` não limita |
| `tuple_exceptions` | `(OSError,)` | Exceções que geram nova tentativa |

Sem `cls_retry_policy`, o download usa esses mesmos padrões.

## `LogEmitter`

Encaminha as mensagens a um `logging.Logger`, recebido em `cls_logger`. Para outro destino, crie uma
subclasse e sobrescreva `log_message(str_message, *, str_level)`.
