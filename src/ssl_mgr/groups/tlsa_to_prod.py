# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Generate TLSA resource record file(s)
"""
# pylint: disable=too-many-locals
from pathlib import Path

from ssl_mgr.utils import copy_path_text_atomic
from ssl_mgr.utils import Log

from .group_data import GroupData


def tlsa_to_production(group: GroupData, prod_group_dir: str | Path) -> bool:
    """
    Copy the tlsa.<apex_domain> to production
    apex_domain dir (aka prod_group_dir)
    """
    log = Log.log
    logsv = Log.logsv

    src_path = Path(group.tlsa_path)
    filename = src_path.name
    dst_path = Path(prod_group_dir) / filename

    #
    # No tlsa file (no dane for this domain) is not an error.
    # Keep production in sync by removing any old copy.
    #
    if not src_path.is_file():
        if dst_path.exists() and not group.opts.debug:
            dst_path.unlink()
        return True

    if group.opts.debug:
        logsv(f'  tlsa_to_production: {src_path} -> {dst_path}\n')
    else:
        err: str = copy_path_text_atomic(src_path, dst_path)
        if err:
            log(err)
            return False
    return True
