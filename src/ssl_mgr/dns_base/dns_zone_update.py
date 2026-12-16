# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
DNS support tools
"""
# pylint: disable=duplicate-code
from pathlib import Path
from ssl_mgr.utils import Log
from ssl_mgr.utils import copy_path_text_atomic


def dns_zone_update(dns_path: str, dns_dir: str | list[str], debug: bool = False) -> bool:
    """
    Copies dns_path to one or more directories dns_dir
     - The dns_dir/dns_path(s) are then included by the dns zone file
     - Used by cbot/auth_push to push acme-challenge RR
     - Used by ssl-mgr to push updated TLSA RR
    """
    #
    # Logzone should be set for process
    #
    log = Log.log
    logsv = Log.logsv
    #
    # save DNS RR file
    #
    if not dns_path:
        logsv('Error dns_zone_update: Missing dns file to copy')
        return False

    if not dns_dir:
        txt = f'copy {dns_path} missing destination directory/directories'
        logsv(f'Error dns_zone_update: {txt}')
        return False

    #
    # Target is one or more directories
    #
    dns_dirs = dns_dir
    if isinstance(dns_dir, str):
        dns_dirs = [dns_dir]

    dns_path_path: Path = Path(dns_path)
    filename: str = dns_path_path.name

    for dest_dir in dns_dirs:
        dst_path = Path(dest_dir) / filename

        if debug:
            logsv(f'debug dns_zone_update : {dns_path} -> {dst_path}')
        else:
            err: str = copy_path_text_atomic(dns_path_path, dst_path)
            if err:
                log(err)
                return False
    return True
