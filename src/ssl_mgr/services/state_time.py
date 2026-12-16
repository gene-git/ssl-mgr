# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Read / Write file with 'action time' file
one action per file.
These are saved in certs/<domain>/service/state/<action>
"""
from pathlib import Path


def read_state_time(fdir: str | Path, fname: str | Path) -> int:
    """
    Get last modified time for "fdir/name"
    """
    if not fdir or not fname:
        return 0

    path: Path = Path(fdir) / fname
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0
