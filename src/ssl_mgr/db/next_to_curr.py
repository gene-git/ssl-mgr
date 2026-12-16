# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
 Make 'next' the new 'curr'
"""
# pylint: disable=invalid-name
import os
from pathlib import Path

from ssl_mgr.utils import current_date_time_str
from ssl_mgr.utils import write_path_text_atomic
from ssl_mgr.utils import Log

from .db_data import SslDbData


def _has_all_needed_files(next_path: Path) -> bool:
    """
    Check that this path holds all the required files:
     - privkey. cert, chain, fullchain, csr and bundle
    """
    logs = Log.logs
    all_ok = True

    required = ('privkey', 'cert', 'csr', 'chain', 'fullchain', 'bundle')

    for file in required:
        file_path = next_path / f'{file}.pem'
        if not file_path.exists():
            all_ok = False
            logs(f'Error next_to_curr: {file} missing from {next_path}\n')
    return all_ok


def _add_info_file(svc_name: str, fpath: Path) -> bool:
    """
    Add file to fpath with current date time
    """
    logs = Log.logs

    info_path = fpath / 'info'

    data = f'# {svc_name} rolled to curr : '
    data += current_date_time_str() + '\n'
    err: str = write_path_text_atomic(data, info_path)
    if err:
        logs(err)
        return False
    return True


def next_to_curr(db: SslDbData) -> bool:
    """
    Update
        curr ==> prev
        next ==> curr
        next ==> None
    """
    lcurr = 'curr'
    lprev = 'prev'
    lnext = 'next'

    logs = Log.logs

    work_dir_path = Path(db.work_dir)

    lnext_path = work_dir_path / lnext
    if not lnext_path.is_symlink():
        logs('Error next_to_curr: no "next" link to make "curr"\n')
        return False
    #
    # Before making next the new curr, ensure it has needed files
    #
    if not _has_all_needed_files(lnext_path):
        return False

    curr_b4 = db.db_names[lcurr]
    next_b4 = db.db_names[lnext]

    lcurr_path = work_dir_path / lcurr
    lprev_path = work_dir_path / lprev

    #
    # Each step is an atomic os.replace() so 'curr' always exists:
    #  1) prev -> target of curr (new symlink renamed over prev)
    #  2) next renamed over curr
    #
    try:
        if lcurr_path.is_symlink():
            curr_targ = lcurr_path.readlink()
            tmp_path = work_dir_path / f'.{lprev}.tmp'
            tmp_path.unlink(missing_ok=True)
            tmp_path.symlink_to(curr_targ)
            os.replace(tmp_path, lprev_path)
            db.db_names[lprev] = curr_b4

        os.replace(lnext_path, lcurr_path)

    except OSError as exc:
        logs(f'Error next_to_curr: {exc}\n')
        return False

    db.db_names[lcurr] = next_b4
    db.db_names[lnext] = ''

    #
    # Add info file in the new 'curr'
    # Ignore any write prob
    #
    _add_info_file(db.service, lcurr_path)
    return True
