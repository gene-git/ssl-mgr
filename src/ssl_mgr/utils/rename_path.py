# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2026-present Gene C <arch@sapience.com>
"""
File rename
"""
from pathlib import Path
from .text import Msg


def rename_path(src: str | Path, dst: str | Path) -> Path | None:
    """
    Rename or move a file from src to dst, returning the destination Path or None
    Must be on same filestem as usual
    :return: The path to new destination or None if error
    """
    if not (src and dst):
        return None

    src_path = Path(src)
    dst_path = Path(dst)

    dst_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        return src_path.rename(dst_path)
    except OSError as exc:
        Msg.msg2('Error', f' : Failed to rename {src_path} -> {dst_path}: {exc}\n', fg='red')
    return None


def rename_backup(fpath: str | Path, suffix: str) -> bool:
    """
    Rename file fpath => fpath.ext
    Any existing fpath.ext is removed
    """
    if not fpath:
        return False

    if not suffix:
        Msg.msg2('Error', f' : rename_backup {fpath} missing suffix\n', fg='red')
        return False

    path = Path(fpath)

    backup = path.with_name(f'{path.name}{suffix}')
    if rename_path(path, backup):
        return True
    return False
