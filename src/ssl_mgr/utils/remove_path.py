# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
 file utils
"""
# pylint: disable=too-many-return-statements
import os
import shutil
from pathlib import Path

from .class_log import Log


def remove_path(path: str | Path) -> bool:
    """
    Remove file or directory and its contents.
    """
    logs = Log.logs

    if not path:
        return False

    path = Path(path)
    if not path.exists():
        return True

    #
    # Handle not a directory
    #
    if path.is_symlink() or path.is_file():
        try:
            os.unlink(path)
        except OSError as exc:
            logs(f' Error removing {path}: {exc}\n')
            return False
        return True

    #
    # not file or dir - bail
    #
    if not path.is_dir():
        logs(f' Error removing {path} - unkown file type.\n')
        return False

    #
    # Directory
    #
    try:
        shutil.rmtree(path)
    except OSError as exc:
        logs(f' Error removing {path} : {exc}.\n')
        return False
    return True
