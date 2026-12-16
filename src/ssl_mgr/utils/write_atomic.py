# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File tools - atomic writes
"""
# pylint: disable=duplicate-code
import os
import stat
import tempfile
from pathlib import Path

from .read_path import read_path_text


def _default_mode() -> int:
    """ mode a normal open() would give a new file (0o666 & ~umask) """
    umask = os.umask(0)
    os.umask(umask)
    return 0o666 & ~umask


def write_path_bytes_atomic(data: bytes, fpath: str | Path, mode: int = -1) -> str:
    """
    Write data to fpath atomically.

    - temp file is created in the same directory with mode 0600, so
      content (e.g. a private key) is never readable by others even briefly.
    - The requested mode (or the umask default) is set before the rename.
    - Data is fsync'ed and the file renamed into place with os.replace().

    :param data: Content to write
    :param fpath: The file path to save content
    :param mode: File mode if > 0 (otherwise usual umask default)
    :return: Empty string if success else error string.
    """
    if not fpath:
        return ''

    path = Path(fpath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        return f'Failed making dirs {path.parent} : {exc}'

    final_mode = mode if mode > 0 else _default_mode()

    tmp_name = ''
    try:
        (fd, tmp_name) = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.tmp')
        with os.fdopen(fd, 'wb') as fob:
            fob.write(data)
            fob.flush()
            os.fchmod(fob.fileno(), final_mode)
            os.fsync(fob.fileno())
        os.replace(tmp_name, path)
        tmp_name = ''

    except (OSError, ValueError) as exc:
        return f'Failed to write file {path} : {exc}'

    finally:
        if tmp_name:
            try:
                os.unlink(tmp_name)
            except OSError:
                pass
    return ''


def write_path_text_atomic(data: str, fpath: str | Path, mode: int = -1) -> str:
    """
    Write utf-8 text to fpath - atomic version.
    See write_path_bytes_atomic().
    :return: Empty string if success else error string.
    """
    if not fpath:
        return ''
    return write_path_bytes_atomic(data.encode('utf-8'), fpath, mode=mode)


def copy_path_text_atomic(src: str | Path, dst: str | Path) -> str:
    """
    Copy local file from src to dst
    - keeps destination mode and filetime the same as source file
      (mode is applied before the file appears at dst).
    Returns empty string if success else the error.
    """
    if not src or not dst:
        return 'Copy file: missing src or dst'

    src_path = Path(src)
    dst_path = Path(dst)

    try:
        src_stat = src_path.stat()
    except OSError:
        return f'Copy file: no such file {src}'

    data = read_path_text(src_path)
    if data is None:
        return f'Copy File: Error reading {src}'

    mode = stat.S_IMODE(src_stat.st_mode)
    error = write_path_text_atomic(data, dst_path, mode=mode)
    if error:
        return error

    # Set file time to match src
    try:
        os.utime(dst_path, ns=(src_stat.st_atime_ns, src_stat.st_mtime_ns))
    except OSError as exc:
        return f'Copy file: failed to set time on {dst}: {exc}'
    return ''
