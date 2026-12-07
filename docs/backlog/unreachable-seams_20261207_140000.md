# #261 e #264 — módulos sem uso e nome antigo do purecalendars

Branch: `refactor/261-drop-unreachable-seams`. Fatia 4 de #263, primeira parte.

## Checklist

- [x] #261: `logs.py` e `logs_emitter.py` apagados
- [x] #264: nome antigo do `purecalendars` removido
- [x] `py.typed` incluído, para que os tipos cheguem a quem instala o pacote

## Decisões

- Apagar, e não ligar: os readers já registram mensagens pelo `LogEmitter` injetado de
  `_internal/utils/retry/`.
- A troca do `br_identifiers` pelo `purepii-br` fica para depois, porque ele exige Python 3.11.

Concluído: mantido como registro.
