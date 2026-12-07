# #224 — descrição do layout real do arquivo de instrumentos

Branch: `docs/224-instruments-file-zip-layout`.

## Checklist

- [x] docstrings e docs deixam de dizer que o `IN{aammdd}.zip` traz um único XML
- [x] contratos de `search_trading_session` com o mesmo texto corrigido
- [x] sem mudança de comportamento: só texto

## Decisões

- O arquivo é um zip dentro de um zip, com um XML por _snapshot_ intradiário; os _snapshots_ são
  cumulativos e o _reader_ lê o de maior `CreDtAndTm`.

Concluído: mantido como registro.
