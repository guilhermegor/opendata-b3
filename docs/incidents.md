# **Registros de incidentes**

O que quebrou neste projeto e o que mudou para que não quebre mais daquela forma. Esta página
mantém o conhecimento de depuração dentro do código, e não no histórico do git nem na memória de
uma única pessoa — o conhecimento que a equipe já pagou uma vez não deveria ser pago duas vezes.

> **Veja também:** [Uso](usage.md) · [Contribuindo](contributing.md) · [Histórico de mudanças](changelog.md).

## Não é um ADR, nem um repositório de lições

Um **ADR** registra uma decisão tomada *antes* de algo dar errado. Um registro de incidente
documenta uma decisão tomada *porque* algo já deu errado — gatilho diferente, público diferente.
Se este projeto adotar ADRs no futuro, mantenha os dois separados em vez de misturá-los num
mesmo balaio.

Também não é uma cópia do repositório de "lições aprendidas" de uma ferramenta de scaffolding.
Esse tipo de repositório responde "o que todo projeto gerado no futuro deve herdar" — esta
página responde "o que afetou *este* código e o que fizemos a respeito". Público diferente,
vida útil diferente.

## Publicada de propósito — anonimize antes de escrever

Esta página vai para o site de documentação publicado, assim como [Uso](usage.md). Um incidente
pode conter detalhes de produção (um nome de host, uma consulta, um sintoma visível ao cliente)
que não devem chegar a um site público — anonimize ou generalize antes de registrar a entrada,
como um postmortem externo omite detalhes internos. Se o site deste projeto for realmente
público e as entradas não puderem ser anonimizadas, exclua `incidents.md` via `exclude_docs` no
`mkdocs.yml` em vez de deixá-la pela metade.

## Formato

Cinco campos, nesta ordem. Mantenha cada um em poucas frases — a entrada deixa de ser escrita no
dia em que preenchê-la leva uma hora.

- **Sintoma** — o que foi observado, não o que estava errado.
- **Como foi encontrado** — a ferramenta, o comando ou o acaso que revelou o problema; "fomos
  cuidadosos" não cabe aqui.
- **Causa raiz** — medida, não presumida.
- **A mudança** — o que agora torna essa classe de falha impossível, ou barulhenta em vez de
  silenciosa.
- **Como saberíamos que regrediu** — o gate, teste ou asserção que pegaria o problema voltando.

---

## Registros

Nenhum incidente registrado até agora.
