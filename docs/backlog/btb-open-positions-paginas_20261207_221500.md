# #292 — leitura completa das páginas do BDI

Branch: `fix/292-open-positions-pages`.

## Checklist

- [x] Ordenação opcional `str_sort` em `_BaseBdiReader`, enviada como `?sort=` (sem ela a URL não muda)
- [x] `BdiBtbLendingOpenPositionsReader` lê todas as páginas, ordenado por `TckrSymb,Market`
- [x] Aviso no log quando um leitor de página única recebe uma página cheia
- [x] Notas do `_base_bdi_reader.py` sobre quais endpoints são paginados corrigidas
- [x] Testes: URL com e sem ordenação, leitura de várias páginas, nomes dos arquivos brutos e aviso
- [x] Página de documentação do leitor atualizada

## Medido ao vivo (04/12/2026)

- `BTBLendingOpenPosition` com `?sort=TckrSymb,Market`: páginas de 1 000, 1 000 e 974 linhas,
  quarta página vazia; 2 974 linhas distintas, únicas em (ticker, mercado).
- Os arquivos brutos se chamam `page_NNNN.json`: a ordenação não entra no nome e não há colisão.

## Decisões

- A asserção da URL gravada na proveniência do leitor existente passou a incluir `?sort=`, porque
  a URL realmente mudou.

## Concluído — mantido como registro

A lista de verificação está toda marcada.
