# #331 - docstring sections gate

Branch: `fix/331-docstring-sections-gate`. Closes #331.

## Checklist

- [x] `bin/check_docstrings.py`: missing docstring / Parameters / Returns / Yields is a hard error outside `tests/`
- [x] Unit tests for the hard errors and the `tests/` soft path
- [x] Document every `src/` function the stricter check flags
- [ ] Follow-up: add `bin/` to the CLI scan targets (about 118 findings in other `bin/*.py` files)
