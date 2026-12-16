# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Copy existing private key and CSR
"""
# pylint: disable=invalid-name
from pathlib import Path

from ssl_mgr.utils import copy_path_text_atomic
from ssl_mgr.utils import Log
from ssl_mgr.db import SslDb


def copy_key_csr(db: SslDb, db_src: str, db_dst: str) -> bool:
    """
    Copy private key and CSR from one database to another
    This is used to make a new 'next' but keeping the CSR
    This allows to keep the key pairs and therefore DNS DANE TLSA
    records don't change as public key is same.
    Since state is from file time we copy that too.
    """
    log = Log.log
    logs = Log.logs

    db_dir_path = Path(db.db_dir)
    src_dir_path = db_dir_path / db_src
    dst_dir_path = db_dir_path / db_dst

    fnames = ('privkey.pem', 'csr.pem')

    for file in fnames:
        src_file_path = src_dir_path / file
        dst_file_path = dst_dir_path / file

        err: str = copy_path_text_atomic(src_file_path, dst_file_path)
        if err:
            log(err)
            logs(f'Error: Failed to copy {src_file_path} -> {dst_file_path}\n')
            return False
    return True
