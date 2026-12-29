"""Adding a reader edits no list (#378): discovery of exports, and the generated reader tables.

Each test builds a throwaway package or docs tree, adds *one new reader's own files*, and asserts
the exports / README / nav pick it up with no hand edit — the acceptance criterion itself.
"""

from functools import partial
import importlib
import importlib.util
from itertools import starmap
from pathlib import Path
import sys
from types import ModuleType

from _fakes import run_all
import pytest

from opendata_b3._internal.utils.discovery import discover_exports


def _load_generator() -> ModuleType:
    """Import ``bin/generate_reader_tables.py`` as a module.

    Returns
    -------
    ModuleType
        The loaded script.
    """
    path_script = Path(__file__).resolve().parents[2] / "bin" / "generate_reader_tables.py"
    cls_spec = importlib.util.spec_from_file_location("_generate_reader_tables", path_script)
    assert cls_spec is not None
    assert cls_spec.loader is not None
    cls_module = importlib.util.module_from_spec(cls_spec)
    sys.modules[cls_spec.name] = cls_module
    cls_spec.loader.exec_module(cls_module)
    return cls_module


@pytest.fixture
def package(tmp_path: Path, *, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Create an importable ``sample_section`` package whose ``__init__`` lists nothing.

    Parameters
    ----------
    tmp_path : pathlib.Path
        Scratch directory.
    monkeypatch : pytest.MonkeyPatch
        Puts ``tmp_path`` on ``sys.path``.

    Returns
    -------
    pathlib.Path
        The package directory.
    """
    path_pkg = tmp_path / "sample_section"
    path_pkg.mkdir()
    (path_pkg / "__init__.py").write_text("", encoding="utf-8")
    (path_pkg / "first.py").write_text("class FirstReader:\n    pass\n", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    yield path_pkg
    run_all(map(sys.modules.pop, [n for n in sys.modules if n.startswith("sample_section")]))


def _exports(path_pkg: Path) -> list[str]:
    """Run discovery against a sample package, as its ``__init__`` would.

    Parameters
    ----------
    path_pkg : pathlib.Path
        The package directory.

    Returns
    -------
    list of str
        The discovered export names.
    """
    importlib.invalidate_caches()
    return discover_exports("sample_section", iter_path=[str(path_pkg)], dict_namespace={})


def test_discovery_picks_up_a_new_reader_module_with_no_list_edit(package: Path) -> None:
    """A new module defining a reader is exported without touching ``__init__``."""
    (package / "second.py").write_text("class SecondReader:\n    pass\n", encoding="utf-8")

    assert _exports(package) == ["FirstReader", "SecondReader"]


def test_discovery_exports_nothing_that_is_not_a_reader(package: Path) -> None:
    """Helpers, private modules and imported classes never become public."""
    (package / "helper.py").write_text(
        "from sample_section.first import FirstReader\n\nclass Helper:\n    pass\n\n"
        "class _PrivateReader:\n    pass\n",
        encoding="utf-8",
    )
    (package / "_base.py").write_text("class BaseReader:\n    pass\n", encoding="utf-8")

    assert _exports(package) == ["FirstReader"]


def _tree(path_root: Path) -> Path:
    """Build a minimal repository with one reader page and generated regions.

    Parameters
    ----------
    path_root : pathlib.Path
        Scratch directory.

    Returns
    -------
    pathlib.Path
        The repository root.
    """
    (path_root / "docs/api/sec").mkdir(parents=True)
    (path_root / "docs/api/sec/index.md").write_text("# Overview\n", encoding="utf-8")
    (path_root / "docs/api/sec/one.md").write_text(
        "---\nnav: One\nreadme: |\n  [`OneReader`](u/one/) — the first.\n---\n\n# One\n",
        encoding="utf-8",
    )
    (path_root / "README.md").write_text(
        "intro\n<!-- readers:sec:start -->\n<!-- readers:sec:end -->\nend\n", encoding="utf-8"
    )
    (path_root / "mkdocs.yml").write_text(
        "nav:\n  - Sec:\n          - One: api/sec/one.md\n",
        encoding="utf-8",
    )
    return path_root


def _sync(mod_gen: ModuleType, *, path_root: Path) -> None:
    """Write the generated files, as ``python bin/generate_reader_tables.py`` does.

    Parameters
    ----------
    mod_gen : ModuleType
        The generator module.
    path_root : pathlib.Path
        The repository root.
    """
    fn_write = partial(Path.write_text, encoding="utf-8")
    run_all(starmap(fn_write, mod_gen.generate(path_root).items()))


@pytest.fixture
def arranged_a_new_page_appears_in_readme(tmp_path: Path) -> tuple:
    """Arrange the case below.

    Adding one page adds its README bullet and nav entry, and nothing else changes.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        str_readme, str_nav, as arranged.
    """
    mod_gen = _load_generator()
    path_root = _tree(tmp_path)
    _sync(mod_gen, path_root=path_root)
    (path_root / "docs/api/sec/two.md").write_text(
        "---\nnav: Two\nreadme: |\n  [`TwoReader`](u/two/) — the second.\n---\n\n# Two\n",
        encoding="utf-8",
    )
    dict_new = mod_gen.generate(path_root)
    str_readme = dict_new[path_root / "README.md"]
    str_nav = dict_new[path_root / "mkdocs.yml"]
    return str_readme, str_nav


def test_a_new_page_appears_in_readme_and_nav_after_naming_onereader_u_one_the_first(
    arranged_a_new_page_appears_in_readme: tuple,
) -> None:
    """A new page appears in readme and nav after naming onereader u one the first."""
    str_readme, _ = arranged_a_new_page_appears_in_readme

    assert "- [`OneReader`](u/one/) — the first.\n- [`TwoReader`](u/two/) — the second.\n" in (
        str_readme
    )


def test_a_new_page_appears_in_readme_and_nav_after_naming_one_api_sec_one_md(
    arranged_a_new_page_appears_in_readme: tuple,
) -> None:
    """A new page appears in readme and nav after naming one api sec one md."""
    _, str_nav = arranged_a_new_page_appears_in_readme

    assert "- One: api/sec/one.md\n" in str_nav


def test_a_new_page_appears_in_readme_and_nav_after_naming_two_api_sec_two_md(
    arranged_a_new_page_appears_in_readme: tuple,
) -> None:
    """A new page appears in readme and nav after naming two api sec two md."""
    _, str_nav = arranged_a_new_page_appears_in_readme

    assert "- Two: api/sec/two.md\n" in str_nav


@pytest.fixture
def arranged_check_fails_when_a_page_is(tmp_path: Path) -> tuple:
    """Arrange this case: the staleness check is red until the tables are regenerated, then green.

    Parameters
    ----------
    tmp_path : Path
        Input of the arrangement.

    Returns
    -------
    tuple
        bool_stale, bool_fresh, as arranged.
    """
    mod_gen = _load_generator()
    path_root = _tree(tmp_path)
    _sync(mod_gen, path_root=path_root)
    (path_root / "docs/api/sec/two.md").write_text(
        "---\nnav: Two\n---\n\n# Two\n", encoding="utf-8"
    )
    bool_stale = any(
        p.read_text(encoding="utf-8") != s for p, s in mod_gen.generate(path_root).items()
    )
    _sync(mod_gen, path_root=path_root)
    bool_fresh = all(
        p.read_text(encoding="utf-8") == s for p, s in mod_gen.generate(path_root).items()
    )
    return bool_stale, bool_fresh


def test_check_fails_when_a_page_is_added_without_regenerating_stale_is_true(
    arranged_check_fails_when_a_page_is: tuple,
) -> None:
    """Check fails when a page is added without regenerating stale is true."""
    bool_stale, _ = arranged_check_fails_when_a_page_is
    assert bool_stale


def test_check_fails_when_a_page_is_added_without_regenerating_fresh_is_true(
    arranged_check_fails_when_a_page_is: tuple,
) -> None:
    """Check fails when a page is added without regenerating fresh is true."""
    _, bool_fresh = arranged_check_fails_when_a_page_is
    assert bool_fresh


def test_a_page_without_nav_front_matter_is_an_error(tmp_path: Path) -> None:
    """A page that never declared its nav title fails loudly instead of vanishing."""
    mod_gen = _load_generator()
    path_root = _tree(tmp_path)
    (path_root / "docs/api/sec/bad.md").write_text("# Bad\n", encoding="utf-8")

    with pytest.raises(ValueError, match="no `nav:`"):
        mod_gen.generate(path_root)


def test_a_section_without_a_marked_region_is_an_error(tmp_path: Path) -> None:
    """A page whose section has no marker region fails instead of dropping out of the nav."""
    mod_gen = _load_generator()
    path_root = _tree(tmp_path)
    (path_root / "docs/api/other").mkdir()
    (path_root / "docs/api/other/page.md").write_text(
        "---\nnav: P\n---\n\n# P\n", encoding="utf-8"
    )

    with pytest.raises(ValueError, match="no region"):
        mod_gen.generate(path_root)


def test_a_nested_start_marker_is_an_error() -> None:
    """A second start marker inside an open region is rejected, not silently swallowed."""
    mod_gen = _load_generator()
    str_text = "<!-- readers:a:start -->\n<!-- readers:b:start -->\n<!-- readers:b:end -->\n"

    with pytest.raises(ValueError, match="inside open"):
        mod_gen.rewrite(str_text, pattern_marker=mod_gen._README_MARKER, fn_render=lambda s: [])


def test_the_entries_of_a_section_in_two_blocks_are_an_error(tmp_path: Path) -> None:
    """A section split in two blocks has no one place to write, so nothing is guessed."""
    mod_gen = _load_generator()
    path_root = _tree(tmp_path)
    (path_root / "mkdocs.yml").write_text(
        "nav:\n  - Sec:\n          - One: api/sec/one.md\n  - Other: faq.md\n"
        "          - One: api/sec/one.md\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="separate blocks"):
        mod_gen.generate(path_root)


def test_a_hand_written_overview_entry_survives_regeneration(tmp_path: Path) -> None:
    """The ``index.md`` entry of a section is not part of the generated block."""
    mod_gen = _load_generator()
    path_root = _tree(tmp_path)
    (path_root / "mkdocs.yml").write_text(
        "nav:\n  - Sec:\n          - Visão geral: api/sec/index.md\n"
        "          - Stale: api/sec/gone.md\n",
        encoding="utf-8",
    )

    _sync(mod_gen, path_root=path_root)

    assert (path_root / "mkdocs.yml").read_text(encoding="utf-8") == (
        "nav:\n  - Sec:\n          - Visão geral: api/sec/index.md\n"
        "          - One: api/sec/one.md\n"
    )


@pytest.mark.parametrize("str_quote", ['"', "'"])
def test_a_quoted_nav_path_belongs_to_its_section(str_quote: str) -> None:
    """YAML allows the path in quotes, and the section is still found."""
    str_entry = f"          - One: {str_quote}api/sec/one.md{str_quote}"

    assert _load_generator()._NAV_ENTRY.match(str_entry)["section"] == "sec"


@pytest.mark.parametrize(
    "str_path", ["api/sec/index.md", '"api/sec/index.md"', "\"api/sec/one.md'", '"api/sec/one.md']
)
def test_an_index_or_a_broken_quote_is_not_a_reader_entry(str_path: str) -> None:
    """The section index is written by hand, and quotes must match."""
    assert _load_generator()._NAV_ENTRY.match(f"          - {str_path}") is None
