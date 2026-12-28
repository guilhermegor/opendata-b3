# #427 — todo leitor público aceita `cls_retry_policy`

Branch: `feat/427-retry-policy-everywhere`.

## Checklist

- [x] Medida por descoberta: 79 de 144 leitores sem o parâmetro (65 `daily_bulletin`,
  12 `platforms`, 2 `market_files`)
- [x] Parâmetro nos quatro construtores, entregue a cada download, páginas extras inclusive
- [x] Teste por descoberta e um teste por construtor alterado, sem rede nem espera
- [x] `docs/api/config.md` e a docstring de `config.py`
- [ ] Frase de `docs/usage.md` (fora deste branch)

## Decisões

- Mesmo padrão dos 65 leitores que já aceitavam: `http_downloader.downloader_for(política)`, que
  sem política devolve a própria `download_file`.
- Comparação antes e depois das três seções (tentativas, URLs e esperas, com o transporte
  simulado respondendo na 1ª, 3ª e nunca): saídas idênticas.
