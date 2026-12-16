# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Unlink a file - no errors
"""
import os
from pathlib import Path


def cbot_unlink_file(file_path: str | Path):
    """
    remove file - no errors
    """
    path = Path(file_path)
    if path.exists():
        try:
            os.unlink(path)
        except OSError:
            pass
