"""Zip extraction seam — idempotent, optional, password-aware.

A reusable place for "unzip this file (maybe password-protected), but only when needed".
``zipfile`` is stdlib, so no coupling seam is strictly required — this module exists for the
*behaviour*: opt-in extraction, idempotent (skip when the target is already present), and a
caller-supplied password (from ``.env``), never hard-coded.

The ``*_to_memory`` functions are the on-disk trio's counterparts for when the extracted
bytes are consumed immediately (parsed, streamed, hashed) and never need to hit the disk —
returning all members, a subset, or a single member.
"""

from __future__ import annotations

import io
import itertools
from pathlib import Path
import zipfile

from opendata_b3._internal.utils.typing import type_checker


@type_checker
def _require_zip(path_zip: Path) -> None:
    """Refuse an archive that does not exist.

    Parameters
    ----------
    path_zip : pathlib.Path
        The archive.

    Raises
    ------
    FileNotFoundError
        If nothing is there.
    """
    if not path_zip.exists():
        raise FileNotFoundError(f"Zip not found: {path_zip}")


@type_checker
def _require_member(cls_zip: zipfile.ZipFile, *, str_member: str, path_zip: Path) -> None:
    """Refuse a member the archive does not hold.

    Parameters
    ----------
    cls_zip : zipfile.ZipFile
        The open archive.
    str_member : str
        The member name.
    path_zip : pathlib.Path
        The archive path, for the error message.

    Raises
    ------
    KeyError
        If the member is absent.
    """
    if str_member not in set(cls_zip.namelist()):
        raise KeyError(f"Member {str_member!r} not in {path_zip}")


@type_checker
def _present_members(cls_zip: zipfile.ZipFile, *, list_members: list[str]) -> list[str]:
    """Return the requested members the archive holds, in the requested order.

    Parameters
    ----------
    cls_zip : zipfile.ZipFile
        The open archive.
    list_members : list of str
        Names wanted.

    Returns
    -------
    list of str
        The names present.
    """
    set_names = set(cls_zip.namelist())
    return [str_member for str_member in list_members if str_member in set_names]


@type_checker
def _password_bytes(str_password: str | None) -> bytes | None:
    """Encode an archive password, treating an empty one as none.

    Parameters
    ----------
    str_password : str or None
        The password.

    Returns
    -------
    bytes or None
        The encoded password.
    """
    return str_password.encode() if str_password else None


@type_checker
def _require_single(list_names: list[str], *, str_what: str, str_where: str) -> str:
    """Return the only name of an archive.

    Parameters
    ----------
    list_names : list of str
        Member names.
    str_what : str
        What one member was expected to be, for the message.
    str_where : str
        The archive's name, for the message.

    Returns
    -------
    str
        The name.

    Raises
    ------
    ValueError
        If there is not exactly one.
    """
    if len(list_names) != 1:
        raise ValueError(f"expected one {str_what} in {str_where}, got {list_names}")
    return list_names[0]


@type_checker
def read_wrapped_text_member(path_zip: Path, *, str_encoding: str) -> tuple[str, str]:
    """Read the one text file of a ZIP wrapped in a self-extracting ``.exe`` inside a ZIP.

    The ``.exe`` is opened as an archive (its MZ stub is skipped) and never run.

    Parameters
    ----------
    path_zip : pathlib.Path
        The outer ZIP.
    str_encoding : str
        Encoding of the text file.

    Returns
    -------
    tuple of (str, str)
        The text member's name and its text.

    Raises
    ------
    ValueError
        If either archive does not hold exactly one member.
    """
    with zipfile.ZipFile(path_zip) as cls_outer:
        str_outer = _require_single(
            cls_outer.namelist(), str_what="member", str_where=path_zip.name
        )
    bytes_exe = extract_member_to_memory(path_zip, str_member=str_outer)
    with zipfile.ZipFile(io.BytesIO(bytes_exe)) as cls_inner:
        str_inner = _require_single(
            cls_inner.namelist(), str_what="text member", str_where=str_outer
        )
        return str_inner, cls_inner.read(str_inner).decode(str_encoding)


@type_checker
def _is_inner_zip(path_member: Path) -> bool:
    """Return whether an extracted member is a ZIP to open.

    The name is tested as text because ``Path.suffix`` differs between versions: from Python
    3.14 ``...zip`` has none, so it would be skipped there and refused elsewhere.

    Parameters
    ----------
    path_member : pathlib.Path
        The extracted member.

    Returns
    -------
    bool
        ``True`` for a name ending in ``.zip``, in any case, with something before it.
    """
    str_name = path_member.name.lower()
    return len(str_name) > len(".zip") and str_name.endswith(".zip")


@type_checker
def _inner_folder(path_inner: Path, *, path_dest_dir: Path) -> Path:
    """Return the folder an inner ZIP is extracted into, named after it.

    The stem of ``...zip`` is ``..`` and that of ``..zip`` is ``.``, so the folder is checked
    after resolution: it must be inside the destination and not the destination itself.

    Parameters
    ----------
    path_inner : pathlib.Path
        The inner ZIP, already extracted.
    path_dest_dir : pathlib.Path
        Where the outer archive was extracted.

    Returns
    -------
    pathlib.Path
        The name without ``.zip``, under ``path_dest_dir``.

    Raises
    ------
    ValueError
        If that folder is not inside ``path_dest_dir``.
    """
    path_folder = path_dest_dir / path_inner.name[: -len(".zip")]
    if path_dest_dir.resolve() not in path_folder.resolve().parents:
        raise ValueError(f"inner archive {path_inner.name!r} would extract outside its own folder")
    return path_folder


@type_checker
def extract_all_nested(path_zip: Path, *, path_dest_dir: Path) -> list[Path]:
    """Extract an archive and, one level down, every ZIP it holds.

    Parameters
    ----------
    path_zip : pathlib.Path
        The archive.
    path_dest_dir : pathlib.Path
        Where to extract; an inner ZIP goes into a folder named after it.

    Returns
    -------
    list of pathlib.Path
        The outer members followed by the inner ones.

    Raises
    ------
    ValueError
        If an inner ZIP's name would put its members outside a folder of their own; nothing of
        that archive is written.
    """
    list_outer = extract_all(path_zip, path_dest_dir=path_dest_dir)
    iter_inner = (
        extract_all(
            path_inner, path_dest_dir=_inner_folder(path_inner, path_dest_dir=path_dest_dir)
        )
        for path_inner in list_outer
        if _is_inner_zip(path_inner)
    )
    return list_outer + list(itertools.chain.from_iterable(iter_inner))


@type_checker
def unzip_if_needed(
    path_zip: Path,
    *,
    path_target: Path,
    bool_enabled: bool,
    str_password: str | None = None,
) -> bool:
    """Extract ``path_zip`` into the target's directory, when enabled and absent.

    Extraction happens only when **all** hold: ``bool_enabled`` is true, the target file is
    not already present, and the zip exists. Otherwise nothing is done (the caller decides
    what an absent target means — e.g. notify + fallback).

    Parameters
    ----------
    path_zip : pathlib.Path
        The (password-protected) zip to extract.
    path_target : pathlib.Path
        The file expected after extraction; if it already exists, extraction is skipped
        (idempotent). Its parent directory is the extraction destination.
    bool_enabled : bool
        Config switch: only extract when true.
    str_password : str, optional
        ZipCrypto password (from ``.env``); ``None`` for an unencrypted zip.

    Returns
    -------
    bool
        ``True`` when extraction was performed, ``False`` when skipped (target already
        present, extraction disabled, or the zip is absent).
    """
    if path_target.exists() or not bool_enabled or not path_zip.exists():
        return False
    extract_all(path_zip, path_dest_dir=path_target.parent, str_password=str_password)
    return True


@type_checker
def extract_members(path_zip: Path, *, path_dest_dir: Path, list_members: list[str]) -> list[Path]:
    """Extract only the named members of ``path_zip`` into ``path_dest_dir``.

    Members absent from the archive are silently skipped (the caller decides what a missing
    member means). Used for large multi-file archives where only a few files are needed.

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to read.
    path_dest_dir : pathlib.Path
        Destination directory (created if absent).
    list_members : list of str
        The archive member names to extract.

    Returns
    -------
    list of pathlib.Path
        The extracted file paths (only those members that were present).

    Raises
    ------
    FileNotFoundError
        If ``path_zip`` does not exist.
    """
    _require_zip(path_zip)
    path_dest_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path_zip) as cls_zip:
        return [
            Path(cls_zip.extract(str_member, path_dest_dir))
            for str_member in _present_members(cls_zip, list_members=list_members)
        ]


@type_checker
def extract_all(
    path_zip: Path, *, path_dest_dir: Path, str_password: str | None = None
) -> list[Path]:
    """Extract every member of ``path_zip`` into ``path_dest_dir``.

    The returned path: ``extract`` strips ``..`` and drives from the name.

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to extract.
    path_dest_dir : pathlib.Path
        Destination directory (created if absent).
    str_password : str, optional
        ZipCrypto password; ``None`` for an unencrypted zip.

    Returns
    -------
    list of pathlib.Path
        The extracted file paths, in archive order.

    Raises
    ------
    FileNotFoundError
        If ``path_zip`` does not exist.
    """
    if not path_zip.exists():
        raise FileNotFoundError(f"Zip not found: {path_zip}")
    path_dest_dir.mkdir(parents=True, exist_ok=True)
    bytes_pwd = str_password.encode() if str_password else None
    with zipfile.ZipFile(path_zip) as cls_zip:
        return [
            Path(cls_zip.extract(str_name, path_dest_dir, bytes_pwd))
            for str_name in cls_zip.namelist()
        ]


@type_checker
def find_member(list_members: list[Path], *, str_name: str) -> Path:
    """Select one extracted member by its **exact** file name.

    Regulatory archives routinely ship members whose names *prefix one another* — e.g.
    ``lamina_fi_202601.csv`` alongside ``lamina_fi_carteira_202601.csv`` and
    ``lamina_fi_rentab_ano_202601.csv``. A ``startswith("lamina_fi_")`` scan therefore
    returns whichever member the archive happened to list first, and the caller parses a
    wholly different layout. The failure is **not loud**: the wrong member may still satisfy
    a lax contract. Even a longer prefix is correct only by accident of the literal chosen —
    the next member the publisher adds can re-break it. Matching the exact name removes the
    class of bug rather than the instance, and the caller almost always knows the reference
    month, so it can name the member exactly.

    Parameters
    ----------
    list_members : list of pathlib.Path
        Extracted paths, as returned by :func:`extract_all` or :func:`extract_members`.
    str_name : str
        The member's exact file name, no directory component (e.g. ``"lamina_fi_202601.csv"``).

    Returns
    -------
    pathlib.Path
        The member whose file name equals ``str_name``.

    Raises
    ------
    ValueError
        If no member matches, naming the wanted member and listing what was available.
    """
    path_found = next(
        (path_member for path_member in list_members if path_member.name == str_name), None
    )
    if path_found is None:
        list_available = sorted(path_member.name for path_member in list_members)
        raise ValueError(f"Archive member not found: {str_name!r}. Available: {list_available}")
    return path_found


@type_checker
def extract_all_to_memory(path_zip: Path, *, str_password: str | None = None) -> dict[str, bytes]:
    """Read every file member of ``path_zip`` into memory, never touching disk.

    The in-memory counterpart of :func:`extract_all` — for when the extracted bytes are
    consumed immediately (parsed, streamed, hashed) and persisting them would be wasteful or
    unwanted. Directory entries are skipped; only file members are returned.

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to read.
    str_password : str, optional
        ZipCrypto password; ``None`` for an unencrypted zip.

    Returns
    -------
    dict of {str: bytes}
        Member name → its decompressed bytes, for every file member.

    Raises
    ------
    FileNotFoundError
        If ``path_zip`` does not exist.
    """
    if not path_zip.exists():
        raise FileNotFoundError(f"Zip not found: {path_zip}")
    bytes_pwd = str_password.encode() if str_password else None
    with zipfile.ZipFile(path_zip) as cls_zip:
        return {
            str_name: cls_zip.read(str_name, pwd=bytes_pwd)
            for str_name in cls_zip.namelist()
            if not str_name.endswith("/")
        }


@type_checker
def extract_members_to_memory(
    path_zip: Path, *, list_members: list[str], str_password: str | None = None
) -> dict[str, bytes]:
    """Read only the named members of ``path_zip`` into memory (absent members skipped).

    The in-memory counterpart of :func:`extract_members` — for large multi-file archives
    where only a few members are needed and the bytes are consumed in place. Members absent
    from the archive are silently skipped (the caller decides what a missing member means).

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to read.
    list_members : list of str
        The archive member names to read.
    str_password : str, optional
        ZipCrypto password; ``None`` for an unencrypted zip.

    Returns
    -------
    dict of {str: bytes}
        Member name → its decompressed bytes, for each requested member that was present.

    Raises
    ------
    FileNotFoundError
        If ``path_zip`` does not exist.
    """
    _require_zip(path_zip)
    bytes_pwd = _password_bytes(str_password)
    with zipfile.ZipFile(path_zip) as cls_zip:
        return {
            str_member: cls_zip.read(str_member, pwd=bytes_pwd)
            for str_member in _present_members(cls_zip, list_members=list_members)
        }


@type_checker
def list_member_names(path_zip: Path) -> list[str]:
    """Return the names of every member of ``path_zip``, extracting nothing.

    The cheap look before the read — for deciding *which* member to pull out of an archive
    whose members are too large to extract speculatively.

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to inspect.

    Returns
    -------
    list of str
        The member names, in archive order.

    Raises
    ------
    FileNotFoundError
        If ``path_zip`` does not exist.
    """
    if not path_zip.exists():
        raise FileNotFoundError(f"Zip not found: {path_zip}")
    with zipfile.ZipFile(path_zip) as cls_zip:
        return cls_zip.namelist()


@type_checker
def peek_member(
    path_zip: Path, *, str_member: str, int_bytes: int, str_password: str | None = None
) -> bytes:
    """Read the **first** ``int_bytes`` of a member, decompressing no further.

    The companion to :func:`list_member_names` for archives whose members carry a header
    worth reading (a declared generation time, a format marker) but whose bodies are far too
    large to extract just to look at the top: the member is streamed and abandoned after the
    requested prefix.

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to read.
    str_member : str
        The archive member name.
    int_bytes : int
        How many decompressed bytes to read from the start of the member.
    str_password : str, optional
        ZipCrypto password; ``None`` for an unencrypted zip.

    Returns
    -------
    bytes
        The member's first ``int_bytes`` bytes (fewer if the member is shorter).

    Raises
    ------
    ValueError
        If ``int_bytes`` is negative. ``read(-1)`` means "read everything" to a file object,
        so a negative value would silently decompress the whole member — the one outcome this
        function exists to avoid.
    FileNotFoundError
        If ``path_zip`` does not exist.
    KeyError
        If ``str_member`` is not present in the archive.
    """
    if int_bytes < 0:
        raise ValueError(f"int_bytes must be non-negative, got {int_bytes}")
    _require_zip(path_zip)
    with zipfile.ZipFile(path_zip) as cls_zip:
        _require_member(cls_zip, str_member=str_member, path_zip=path_zip)
        with cls_zip.open(str_member, pwd=_password_bytes(str_password)) as file_member:
            return file_member.read(int_bytes)


@type_checker
def extract_member_to_memory(
    path_zip: Path, *, str_member: str, str_password: str | None = None
) -> bytes:
    """Read a single named member of ``path_zip`` into memory.

    The single-member in-memory read — for pulling one known file out of an archive without
    writing anything to disk.

    Parameters
    ----------
    path_zip : pathlib.Path
        The zip to read.
    str_member : str
        The archive member name to read.
    str_password : str, optional
        ZipCrypto password; ``None`` for an unencrypted zip.

    Returns
    -------
    bytes
        The decompressed bytes of ``str_member``.

    Raises
    ------
    FileNotFoundError
        If ``path_zip`` does not exist.
    KeyError
        If ``str_member`` is not present in the archive.
    """
    _require_zip(path_zip)
    with zipfile.ZipFile(path_zip) as cls_zip:
        _require_member(cls_zip, str_member=str_member, path_zip=path_zip)
        return cls_zip.read(str_member, pwd=_password_bytes(str_password))
