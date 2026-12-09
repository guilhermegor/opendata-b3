# #338 — User-Agent nas requisições de faixa do remote_zip

Branch: `fix/338-remote-zip-user-agent`.

## Checklist

- [x] `User-Agent: opendata-b3/<versão>` em toda requisição de faixa
- [x] Teste unitário do cabeçalho

## Decisões

- A versão é resolvida uma vez, no módulo, com `resolve_package_version`.
- O host recusa `Python-urllib/x.y` com 403 e aceita qualquer outro agente.
