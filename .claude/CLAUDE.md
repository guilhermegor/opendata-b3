# Shared conventions

Adapted from the BlueprintX shared file for this library. `AGENTS.md` wins where they differ.

## Boundaries

- **The seam knows the vendor; the callers do not.** One module imports and types a dependency,
  and everything else imports that module. On the day the dependency is replaced, one file should
  change.
- **Externalise text only when someone other than the code's author edits it**, and you can name
  the occasion.
- **Derive a list from the declaration that already exists** instead of repeating it: two copies
  can disagree silently.

## Data handling

- Validation rejects sentinel values (`"nan"`, blank, out of range), not only wrong types.
- Normalise a join key with the same helper on both sides, as each frame is read (for CNPJ,
  `_internal.utils.br_identifiers.unmask_cnpj`).

## Naming conventions (Python)

Every variable name starts with a type prefix. No bare names, no underscore prefixes for instances.

| Prefix | Type | Prefix | Type |
|--------|------|--------|------|
| `cls_` | class instance | `list_` | `list` |
| `float_` | `float` | `tuple_` | `tuple` |
| `decimal_` | `Decimal` | `dict_` | `dict` (parsed) |
| `int_` | `int` | `json_` | raw JSON string |
| `str_` | `str` | `df_` | `pd.DataFrame` |
| `bool_` | `bool` (or `is_`/`has_`/`can_`) | `series_` | `pd.Series` |
| `dt_` | `datetime`/`date` | `arr_` | `np.ndarray` |
| `path_` | `pathlib.Path` | `bytes_` | `bytes` |
| `fn_` | `Callable` (standalone vars only — not class methods/attrs) | `re_` | `re.Pattern` |
| `set_` | `set`/`frozenset` | | |

`json_` = raw unparsed JSON string; `dict_` = already a Python dict.

## File names

- Output files: `name-like-this_YYYYMMDD_HHMMSS.<ext>`.
- New workflow files are kebab-case `.yml`. Existing `.yaml` files keep their names: required
  checks and PyPI trusted publishing depend on them.

## Runtime type checking

`_internal/utils/typing` checks arguments against annotations at run time:
`metaclass=TypeChecker` on a class, `@type_checker` on a function. A violation raises
`TypeError`, and `bool` is not accepted where `int` is annotated. The knobs are in
`typing/policy.py`. Containers are sampled, not walked. A bare `Mock` fails a typed parameter:
use `Mock(spec=...)`.

## Disclaimers and credits

They go in the README footer `<sub>` line and in `mkdocs.yml` `copyright:`, never in the body.

## Project memory

The root `CLAUDE.md` stays a thin index. Domain detail goes in the `AGENTS.md` of its folder,
each with a `CLAUDE.md` that imports it, so it loads only when that folder is read. Never `@`-import
a leaf from the root: the import is eager. A rule that must not be broken belongs in a gate or a
permission, not in prose.
