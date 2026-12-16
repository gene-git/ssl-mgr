# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Set up a new "next" directory and symlink
"""
# pylint: disable=invalid-name
from pathlib import Path

from ssl_mgr.utils import current_date_time_str
from ssl_mgr.utils import (make_dir_path, make_symlink)
from ssl_mgr.utils import Log

from .db_data import SslDbData


def new_next(db: SslDbData, date_str: str = '') -> bool:
    """
    Make new db/date and set next symlink to point to it
     - allow caller to set date_str so can use same one for application run
    """
    lnext = 'next'
    if not date_str:
        date_str = current_date_time_str()

    db.db_names[lnext] = date_str
    next_path: Path = Path(db.db_dir) / date_str

    if not make_dir_path(next_path):
        return False

    #
    # Create 'next' symlink target
    #
    lname_path = Path(db.work_dir) / lnext
    target_rel_path = Path('db') / date_str
    if not make_symlink(target_rel_path, lname_path):
        Log.logs(f'Error: failed to create symlink {lname_path} -> {target_rel_path}\n')
        return False

    return True
