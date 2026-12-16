# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2026-present Gene C <arch@sapience.com>
"""
Read text or binary file using Path
"""
from pathlib import Path

from .text import Msg


def _read_path_any(fpath: str | Path, binary: bool = False, verb: bool = False) -> tuple[str | None, bytes | None]:
    """
    Read entire content of fpath using Path.read_xxx().
    When binary is False, then uses utf-8.

    :param fpath: The path of file to read
    :param binary: If true treat file as binary else utf-8
    :param verb: If then errors are printed using Msg otherwise silent.

    :returns: tuple (content_string, content_binary)
              content is None if an error
    """
    if not fpath:
        if verb:
            Msg.msg2('Error', ' : _read_path_any: missing  file\n', fg='red')
        return (None, None)

    path = Path(fpath)
    if not path.is_file():
        if verb:
            Msg.msg2('Error', f' : No such file : {fpath}\n', fg='red')
        return (None, None)

    try:
        if binary:
            return ('', path.read_bytes())
        return (path.read_text(encoding="utf-8"), b'')

    except PermissionError:
        if verb:
            Msg.msg2('Error', f' : Permission denied: {path}\n', fg='red')

    except UnicodeDecodeError as exc:
        if verb:
            Msg.msg2('Error', f' : Invalid UTF-8 in {path}: {exc}\n', fg='red')

    except OSError as exc:
        if verb:
            Msg.msg2('Error', f' : Failed to read {path}: {exc}\n', fg='red')

    return (None, None)


def read_path_text(fpath: str | Path, verb: bool = False) -> str | None:
    """
    Read entire content of fpath using Path.read_xxx().

    :param fpath: The path of file to read
    :returns: content or None if an error
    """
    (content, _) = _read_path_any(fpath, verb=verb)
    return content


def read_path_binary(fpath: str | Path, verb: bool = False) -> bytes | None:
    """
    Read entire content of fpath using Path.read_xxx().

    :param fpath: The path of file to read
    :returns: content or None if an error
    """
    (_, content) = _read_path_any(fpath, verb=verb)
    return content
