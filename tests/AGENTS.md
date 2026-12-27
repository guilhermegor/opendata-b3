# AGENTS.md — `tests/`

## Layout

```
tests/
    conftest.py     # blocks network access for every test
    unit/           # flat: one test_<subject>.py per reader, helper or bin/ gate
    integration/    # the bin/ scripts run as processes
    fixtures/       # real B3 artifacts, cut down to a few records
```

Run the unit suite with `poe unit_tests` (`pytest tests/unit/`). CI runs it on Linux, macOS and
Windows, from Python 3.11 up.

## Conventions

- pytest-style functions and fixtures, never `unittest.TestCase`.
- Import through the installed package (`opendata_b3...`), never through `src.`.
- **No network.** `conftest.py` refuses every connection. Replace the download seam at its own
  module boundary, `opendata_b3._internal.utils.http_downloader.download_file`, with a fake that
  writes the payload to `path_dest`. `@pytest.mark.allow_network` is the only opt-out.
- **Fixtures are real rows.** A hand-written file only repeats what the code already assumes.
  Keep the archive's real shape (a ZIP inside a ZIP stays one).
- Compare decimals with `Decimal`, never `float`.
- The runtime checker rejects a bare `Mock` for a typed parameter: use `Mock(spec=...)`.
- `test_api_boundary.py` freezes the public surface. A new public name changes it on purpose.
- A test of a `bin/` script loads it by path, since `bin/` is not a package.
