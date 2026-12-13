# #301 — surface scenarios reader by HTTP byte range

Branch: `feat/301-surface-scenarios`. Closes #301.

## Checklist

- [x] `remote_zip`: list members from the ZIP tail, stream one member by range with zlib
- [x] `SurfaceScenariosReader`: `list_factors`, `read_day0`, `iter_scenarios`, `read`
- [x] FP name lookup: 300 s timeout, retries, `name_status`, `on_fp_error="raise"`
- [x] Contract, unit tests with mocked ranges, pt-BR docs page, README, nav, API snapshot
- [ ] Owner: align column names with B3's layout xlsx
- [ ] Owner: stamp streamed chunks with URL, member and collection time instead of a content hash
