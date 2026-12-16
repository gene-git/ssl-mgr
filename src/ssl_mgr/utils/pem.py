# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File tools
"""
from pathlib import Path

from .read_path import read_path_text
from .write_atomic import write_path_bytes_atomic


def write_pem(pem: bytes, in_dir: str | Path, pem_file: str | Path, mode: int = -1) -> bool:
    """
    write pem byte string to file (atomically).
     - mode: if > 0, the file is created with this mode (e.g. 0o600 for keys)
       so it is never readable with wider permissions.
    """
    if not (pem and in_dir and pem_file):
        return False

    path = Path(in_dir) / Path(pem_file)
    error: str = write_path_bytes_atomic(pem, path, mode=mode)
    if error:
        return False
    return True


def read_pem(in_dir: str | Path, pem_file: str | Path) -> bytes:
    """
    read pem file and return PEM byte string
    """
    pem = b''
    if not (in_dir and pem_file):
        return pem

    path = Path(in_dir) / pem_file
    pem_str: str | None = read_path_text(path)
    if pem_str:
        pem = pem_str.encode('utf-8')
    return pem
