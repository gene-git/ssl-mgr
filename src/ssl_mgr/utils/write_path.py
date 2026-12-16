# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File tools
"""
# pylint: disable=duplicate-code
import os
from pathlib import Path


def write_path_text(data: str, fpath: str | Path, mode: int = -1) -> str:
    """
    Write data to fpath.

    :param data: The utf-8 content to write to file
    :param fpath: The file path to save content
    :param mode: Set the file mode if > 0
    :return: Empty string if success else error string.
    """
    if not fpath:
        return ''

    #
    # Create any needed directories
    #
    error: str = ''
    path = Path(fpath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        path_dir = path.parent
        error = f'Failed making dirs {path_dir} : {exc}'
        return error

    #
    # write file
    #
    try:
        path.write_text(data, encoding='utf-8')
    except (OSError, ValueError) as exc:
        error = f'Failed to write file {path.name} : {exc}'
        return error

    #
    # Set the mode
    # - small race between write and chmod which is fine - keeps code simple
    # - file was written above so no need for exception check
    #
    if mode > 0:
        os.chmod(path, mode)
    return ''


def append_path_text(data: str, fpath: str | Path, mode: int = -1) -> str:
    """
    Write data to fpath or append if file exists
    If mode is provided set mode after file is created,

    :param data: The utf-8 content to write to file
    :param fpath: The file path to save content
    :param mode: Set the file mode if > 0
    :return: Empty string if success else error string.
    """
    if not fpath:
        return ''

    #
    # Create any needed directories
    #
    error: str = ''
    path = Path(fpath)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
    except (OSError, ValueError) as exc:
        path_dir = path.parent
        error = f'Failed making dirs {path_dir} : {exc}'
        return error

    #
    # write file
    #
    try:
        with path.open('a', encoding='utf-8') as fob:
            fob.write(data)
    except (OSError, ValueError) as exc:
        error = f'Failed to write file {path.name} : {exc}'
        return error

    #
    # Set the mode
    # - small race between write and chmod which is fine - keeps code simple
    # - file was written above so no need for exception check
    #
    if mode > 0:
        os.chmod(path, mode)
    return ''
