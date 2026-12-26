# #378 — adicionar um _reader_ não edita mais nenhuma lista compartilhada

Branch: `refactor/378-generated-reader-lists`. Closes #378.

## Checklist

- [x] `__all__` das seções (`src/opendata_b3/<secao>/__init__.py`) descoberto dos módulos no disco
- [x] `__all__` dos contratos (seções e agregador) descoberto do mesmo jeito
- [x] `test_api_boundary.py` compara a API pública com os _readers_ lidos do código-fonte (AST)
- [x] tabelas do README e do `mkdocs.yml` geradas por `bin/generate_reader_tables.py`, sem mudar o conteúdo
- [x] checagem de tabelas desatualizadas no pre-commit e no CI (`tests.yaml`)
- [x] teste que adiciona um _reader_ de exemplo e não precisa editar lista alguma
- [x] gates estáticos (`check_all_exports`, `check_unreachable_modules`, `check_docs_code_refs`) entendem a descoberta
- [x] `read()` duplicado e atributos `str_file_code`/`str_row_tag` da base de instrumentos — fora do escopo, registrado no corpo do PR

Completed — kept as a record.
