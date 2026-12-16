# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Copy apex domain TLSA resource record file to the DNS server include dir(s)
"""
from pathlib import Path

from ssl_mgr.compare import compare_files
from ssl_mgr.dns_base import dns_zone_update
from ssl_mgr.utils import Log

from .group_data import GroupData


def tlsa_dns_out_of_date(group: GroupData) -> bool:
    """
    Return True if any dns tlsa_dirs copy of tlsa.<apex_domain>
    differs from our current one.

    Comparing actual files (rather than relying on 'changed this run')
    means an interrupted run is repaired on the next run.
    """
    opts = group.opts
    if not (opts.dns and opts.dns.tlsa_dirs):
        return False

    src_path = Path(group.tlsa_path)
    if not src_path.is_file():
        return False

    tlsa_dirs = opts.dns.tlsa_dirs
    if isinstance(tlsa_dirs, str):
        tlsa_dirs = [tlsa_dirs]

    for tlsa_dir in tlsa_dirs:
        dst_path = Path(tlsa_dir) / src_path.name
        if not compare_files(src_path, dst_path, comment_char=';'):
            return True
    return False


def tlsa_copy_to_dns_serv(group: GroupData) -> bool:
    """
    Copy the tlsa record file for apex domain to dns server dir(s).
    It is then included in zone files and ready to be signed and pushed out.

    Called by the application as part of the final DNS step - i.e. only after
    certs have been copied to production and non-DNS servers restarted.
    """
    opts = group.opts
    logsv = Log.logsv

    if not (opts.dns and opts.dns.tlsa_dirs):
        Log.logs('Warning: tlsa_copy_to_dns_serv missing dns.tlsa_dirs - skipped\n')
        return False

    logsv(f' copy tlsa for {group.apex_domain} to dns_server dirs\n')
    return dns_zone_update(group.tlsa_path, opts.dns.tlsa_dirs, debug=opts.debug)
