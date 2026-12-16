# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Return file timestamps
"""
import os
from pathlib import Path


def file_timestamp(fpath: str | Path) -> tuple[int, int]:
    """
    Check file atime and mtime.

    :param fpath: File to check
    :returns: Tuple of (atime_ns, mtime_ns (nanoseconds))
              If fille to found or sta fails return -1
    """
    nothing: tuple[int, int] = (-1, -1)
    if not fpath:
        return nothing

    try:
        stat = os.stat(fpath)
    except OSError:
        return nothing

    return (stat.st_atime_ns, stat.st_mtime_ns)
