"""Generate the reader lists in ``README.md`` and the reader entries in ``mkdocs.yml``.

Every reader owns one page, ``docs/api/<section>/<module>.md``. That page's YAML front matter is
the reader's published metadata, so a new reader adds *only its own files* and never edits the
README or the nav (the edit that made every pair of reader pull requests conflict, #378):

``nav``
    The page's title in the mkdocs nav, exactly as it is written there (quotes included).
    Required for every page.
``nav_order`` / ``readme_order``
    Optional integer sort keys. Pages without one sort after those with one, by module name, so a
    new page needs neither; they only pin the order the lists had before they were generated.
``readme``
    Optional block scalar: the page's README bullet, verbatim. A page without it is not listed.
``readme_group`` / ``readme_group_head``
    Optional. Pages sharing a ``readme_group`` render as one bullet with a nested list: the
    member carrying ``readme_group_head`` supplies the bullet's lead-in text, and every member's
    ``readme`` is one item (the last two are joined with " e", the last ends with a period).

In ``README.md`` the generated regions sit between ``readers:<section>:start`` /
``readers:<section>:end`` HTML comments. In ``mkdocs.yml`` a section's region is the block of nav
entries that point at ``api/<section>/<module>.md``, ``index.md`` excepted; the block must be
contiguous, and a section's first entry is written by hand. Everything outside the regions stays
hand-written. ``--check`` writes nothing and exits 1 when a committed region differs from what the
pages produce; it is wired into pre-commit.

Stdlib only, so it runs anywhere the repository is checked out.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
import re
import sys


_ROOT = Path(__file__).resolve().parents[1]
_API_DIR = "docs/api"
_NAV_INDENT = " " * 10
_README_MARKER = re.compile(r"^<!-- readers:(?P<section>\w+):(?P<edge>start|end) -->$")
_NAV_ENTRY = re.compile(
    r"""^\s*- (?:.+: )?(?P<quote>["']?)api/(?P<section>\w+)/(?!index\.md)[\w-]+\.md(?P=quote)$"""
)
_LAST_ORDER = 10**9


@dataclass(frozen=True)
class Page:
    """The reader metadata carried by one API page's front matter."""

    section: str
    module: str
    nav: str | None
    nav_order: int
    readme_order: int
    readme: str | None
    group: str | None
    group_head: str | None


def parse_front_matter(str_text: str) -> dict[str, str]:
    """Return the ``key: value`` pairs of a page's front matter, block scalars joined by newline.

    Parameters
    ----------
    str_text : str
        The page's full text.

    Returns
    -------
    dict
        Raw values (no YAML unquoting); empty when the page has no front matter.
        Items: ``str to str``.
    """
    list_lines = str_text.split("\n")
    if not list_lines or list_lines[0] != "---":
        return {}
    dict_meta: dict[str, str] = {}
    str_block_key: str | None = None
    for str_line in list_lines[1:]:
        if str_line == "---":
            break
        if str_block_key is not None and str_line.startswith("  "):
            dict_meta[str_block_key] += "\n" + str_line[2:]
            continue
        str_key, _, str_value = str_line.partition(":")
        str_value = str_value.strip()
        if str_value == "|":
            str_block_key = str_key
            dict_meta[str_key] = ""
            continue
        str_block_key = None
        dict_meta[str_key] = str_value
    return {k: v.removeprefix("\n") if v.startswith("\n") else v for k, v in dict_meta.items()}


def load_pages(path_root: Path = _ROOT) -> list[Page]:
    """Read every ``docs/api/<section>/<module>.md`` page except the section ``index.md``.

    Parameters
    ----------
    path_root : pathlib.Path
        The repository root.

    Returns
    -------
    list
        One entry per page, in directory order.
        Items: ``Page``.
    """
    list_pages: list[Page] = []
    for path_page in sorted((path_root / _API_DIR).glob("*/*.md")):
        if path_page.name == "index.md":
            continue
        dict_meta = parse_front_matter(path_page.read_text(encoding="utf-8"))
        list_pages.append(
            Page(
                section=path_page.parent.name,
                module=path_page.stem,
                nav=dict_meta.get("nav"),
                nav_order=int(dict_meta.get("nav_order", _LAST_ORDER)),
                readme_order=int(dict_meta.get("readme_order", _LAST_ORDER)),
                readme=dict_meta.get("readme"),
                group=dict_meta.get("readme_group"),
                group_head=dict_meta.get("readme_group_head"),
            )
        )
    return list_pages


def render_nav(list_pages: list[Page], *, str_section: str) -> list[str]:
    """Return the mkdocs nav lines of one section's pages.

    Parameters
    ----------
    list_pages : list
        Every page.
        Items: ``Page``.
    str_section : str
        The section directory name.

    Returns
    -------
    list
        One ``- <title>: <path>`` line per page.
        Items: ``str``.

    Raises
    ------
    ValueError
        When a page has no ``nav`` front matter.
    """
    list_section = sorted(
        (p for p in list_pages if p.section == str_section), key=lambda p: (p.nav_order, p.module)
    )
    list_lines: list[str] = []
    for page in list_section:
        if page.nav is None:
            raise ValueError(
                f"{_API_DIR}/{page.section}/{page.module}.md has no `nav:` front matter"
            )
        list_lines.append(f"{_NAV_INDENT}- {page.nav}: api/{page.section}/{page.module}.md")
    return list_lines


def _render_group(list_members: list[Page]) -> list[str]:
    """Return the bullet and nested items of one ``readme_group``.

    Parameters
    ----------
    list_members : list
        The group's pages, in README order.
        Items: ``Page``.

    Returns
    -------
    list
        The lead-in bullet followed by one indented line per member.
        Items: ``str``.

    Raises
    ------
    ValueError
        When no member carries ``readme_group_head``.
    """
    list_heads = [p.group_head for p in list_members if p.group_head]
    if not list_heads:
        raise ValueError(f"readme_group {list_members[0].group!r} has no readme_group_head")
    list_lines = [f"- {list_heads[0]}"]
    int_last = len(list_members) - 1
    for int_idx, page in enumerate(list_members):
        str_end = "." if int_idx == int_last else (" e" if int_idx == int_last - 1 else ",")
        list_lines.append(f"  {page.readme}{str_end}")
    return list_lines


def render_readme(list_pages: list[Page], *, str_section: str) -> list[str]:
    """Return the README bullet lines of one section.

    Parameters
    ----------
    list_pages : list
        Every page.
        Items: ``Page``.
    str_section : str
        The section directory name.

    Returns
    -------
    list
        The bullets, in README order, with grouped pages folded into one nested bullet.
        Items: ``str``.
    """
    list_section = sorted(
        (p for p in list_pages if p.section == str_section and p.readme is not None),
        key=lambda p: (p.readme_order, p.module),
    )
    list_lines: list[str] = []
    set_done: set[str] = set()
    for page in list_section:
        if page.group is None:
            list_lines.append("- " + (page.readme or "").replace("\n", "\n  "))
            continue
        if page.group in set_done:
            continue
        set_done.add(page.group)
        list_lines += _render_group([p for p in list_section if p.group == page.group])
    return list_lines


def rewrite(
    str_text: str, *, pattern_marker: re.Pattern[str], fn_render: Callable[[str], list[str]]
) -> str:
    """Replace every marked region of a text with freshly rendered lines.

    Parameters
    ----------
    str_text : str
        The file content.
    pattern_marker : re.Pattern
        Matches a start or end marker line, with ``section`` and ``edge`` groups.
    fn_render : callable
        ``section -> list of lines`` for the region body.

    Returns
    -------
    str
        The content with every region replaced.

    Raises
    ------
    ValueError
        When a start marker has no matching end marker.
    """
    list_out: list[str] = []
    str_open: str | None = None
    for str_line in str_text.split("\n"):
        match = pattern_marker.match(str_line)
        if match and match["edge"] == "start":
            if str_open is not None:
                raise ValueError(f"start marker for {match['section']!r} inside open {str_open!r}")
            str_open = match["section"]
            list_out.append(str_line)
            list_out += fn_render(str_open)
        elif match and match["edge"] == "end":
            if str_open != match["section"]:
                raise ValueError(f"end marker for {match['section']!r} without its start")
            str_open = None
            list_out.append(str_line)
        elif str_open is None:
            list_out.append(str_line)
    if str_open is not None:
        raise ValueError(f"start marker for {str_open!r} has no end marker")
    return "\n".join(list_out)


def _require_regions(
    str_text: str, *, pattern_marker: re.Pattern[str], set_sections: set[str], str_name: str
) -> None:
    """Fail when a section with pages has no marked region, which would drop it silently.

    Parameters
    ----------
    str_text : str
        The file content.
    pattern_marker : re.Pattern
        Matches a start or end marker line.
    set_sections : set
        Sections that have pages to render into this file.
        Items: ``str``.
    str_name : str
        The file name, for the message.

    Raises
    ------
    ValueError
        When a section has pages but no start marker, or a marker names a section with none.
    """
    set_marked = {
        m["section"]
        for m in map(pattern_marker.match, str_text.split("\n"))
        if m and m["edge"] == "start"
    }
    if set_sections - set_marked:
        raise ValueError(
            f"{str_name} has no region for section(s) {sorted(set_sections - set_marked)}"
        )
    if set_marked - set_sections:
        raise ValueError(
            f"{str_name} has a region for section(s) with no pages: "
            f"{sorted(set_marked - set_sections)}"
        )


def _nav_block(list_lines: list[str], *, str_section: str) -> range:
    """Return the positions of one section's nav entries.

    Parameters
    ----------
    list_lines : list
        The lines of ``mkdocs.yml``.
        Items: ``str``.
    str_section : str
        The section directory name.

    Returns
    -------
    range
        The contiguous block of entries.

    Raises
    ------
    ValueError
        When the entries sit in more than one block.
    """
    list_at = [
        int_at
        for int_at, str_line in enumerate(list_lines)
        if (match := _NAV_ENTRY.match(str_line)) and match["section"] == str_section
    ]
    range_block = range(list_at[0], list_at[-1] + 1)
    if len(list_at) != len(range_block):
        raise ValueError(
            f"mkdocs.yml: the nav entries of section {str_section!r} are in separate blocks "
            f"(lines {[int_at + 1 for int_at in list_at]}); keep them together"
        )
    return range_block


def rewrite_nav(str_text: str, *, list_pages: list[Page]) -> str:
    """Replace each section's block of nav entries with the entries its pages produce.

    Parameters
    ----------
    str_text : str
        The content of ``mkdocs.yml``.
    list_pages : list
        Every page.
        Items: ``Page``.

    Returns
    -------
    str
        The content with every block replaced.

    Raises
    ------
    ValueError
        When a section has pages but no entry, an entry names a section with no page, or a
        section's entries are in more than one block.
    """
    list_lines = str_text.split("\n")
    set_sections = {page.section for page in list_pages}
    set_listed = {m["section"] for m in map(_NAV_ENTRY.match, list_lines) if m}
    if set_sections - set_listed:
        raise ValueError(
            f"mkdocs.yml has no region for section(s) {sorted(set_sections - set_listed)}: "
            f"write the first nav entry of each by hand"
        )
    if set_listed - set_sections:
        raise ValueError(
            f"mkdocs.yml has nav entries for section(s) with no pages: "
            f"{sorted(set_listed - set_sections)}"
        )
    for str_section in sorted(set_sections):
        range_block = _nav_block(list_lines, str_section=str_section)
        list_lines[range_block.start : range_block.stop] = render_nav(
            list_pages, str_section=str_section
        )
    return "\n".join(list_lines)


def generate(path_root: Path = _ROOT) -> dict[Path, str]:
    """Return the expected content of every generated file.

    Parameters
    ----------
    path_root : pathlib.Path
        The repository root.

    Returns
    -------
    dict
        ``README.md`` and ``mkdocs.yml`` with their regions regenerated.
        Items: ``pathlib.Path to str``.
    """
    list_pages = load_pages(path_root)
    path_readme = path_root / "README.md"
    path_mkdocs = path_root / "mkdocs.yml"
    _require_regions(
        path_readme.read_text(encoding="utf-8"),
        pattern_marker=_README_MARKER,
        set_sections={p.section for p in list_pages if p.readme is not None},
        str_name="README.md",
    )
    return {
        path_readme: rewrite(
            path_readme.read_text(encoding="utf-8"),
            pattern_marker=_README_MARKER,
            fn_render=lambda s: render_readme(list_pages, str_section=s),
        ),
        path_mkdocs: rewrite_nav(path_mkdocs.read_text(encoding="utf-8"), list_pages=list_pages),
    }


def main(list_argv: list[str] | None = None) -> int:
    """Regenerate the tables, or with ``--check`` fail when they are stale.

    Parameters
    ----------
    list_argv : list, optional
        Command-line arguments.
        Items: ``str``.

    Returns
    -------
    int
        0 when up to date (or after writing), 1 when ``--check`` finds a stale file.
    """
    cls_parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    cls_parser.add_argument("--check", action="store_true", help="exit 1 if a file is stale")
    cls_args = cls_parser.parse_args(list_argv)
    list_stale: list[Path] = []
    for path_file, str_expected in generate().items():
        if path_file.read_text(encoding="utf-8") == str_expected:
            continue
        list_stale.append(path_file)
        if not cls_args.check:
            path_file.write_text(str_expected, encoding="utf-8")
    if cls_args.check and list_stale:
        names = ", ".join(p.name for p in list_stale)
        print(f"stale reader tables in {names}: run `python bin/generate_reader_tables.py`")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
