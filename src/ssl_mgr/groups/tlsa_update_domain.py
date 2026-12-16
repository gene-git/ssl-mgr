# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Generate TLSA resource record file(s)
"""
# pylint: disable=too-many-locals
# pylint: disable=too-many-branches
import os
from pathlib import Path

from ssl_mgr.utils import merge_lists
from ssl_mgr.utils import write_path_text_atomic
from ssl_mgr.utils import read_path_text
from ssl_mgr.utils import file_timestamp
from ssl_mgr.utils import Log
from ssl_mgr.config import is_wildcard_services

from .group_data import GroupData


def _data_rows_clean(header: str, data: str, current_data_rows: list[str]) -> list[str]:
    """
    Return list of clean rows
    strip dups and return updated list of rows
    """
    new_data_rows: list[str] = list(current_data_rows)
    new_data_rows.append(header)
    if not data:
        return new_data_rows

    #
    # Strip comments and comment dups
    #
    data_rows = data.splitlines()
    for row in data_rows:
        if row.startswith(';;'):
            continue

        # comment out duplicate rows
        this_row = ''
        if row in new_data_rows:
            this_row += ';; '
        this_row += row
        new_data_rows.append(this_row)
    return new_data_rows


def tlsa_update_domain(group: GroupData) -> bool:
    """
    Creates the final tlsa for apex domain (group)
    file consisting any nonempty :
      - <svc>/curr/tlsa.rr + <svc>/next/tlsa.rr

    Resuling tlsa file located in certs/apex_domain/tlsa.<apex_domain>
    contains combined tlsa for all services.
    Usually only one <svc> has a tlsa file for this domain
    time stamp should be the 'latest' of any tlsa.rr file
    Its fine to have multiple tlsa records - thats what happens
    during renewal (aka phase 1 roll) where 1 record
    has curr and other uses next

    This combined apex_domain tlsa file is copied to a dns directory
    for the apex_domain zone file, which pulls it into the zone
    file using $INCLUDE.
    During 1st phase of key roll, tlsa needs both curr and
    next tlsa records - this is normal for 'renew'. 2nd roll phase
    (called 'roll') rolls next to be new current and pushes out updates.

    ** Important **
    In order to ensure all tlsa files are kept we include union
    of all services from config file plus command line.
    Otheriwse running 1 service with no tlsa could just
    create empty group level one.
    """
    log = Log.log
    logs = Log.logs

    opts = group.opts
    apex_domain = group.grp_name

    #
    # Create tlsa.<apex_domain> from all individual tlsa.rr files
    #
    apex_tlsa_path = group.tlsa_path

    phase = 'normal'
    if opts.roll:
        phase = 'roll next to curr'

    #
    # merge separate tlsa files into apex_domain tlsa file
    #  - since keys may be reused avoid duplicates across curr/next
    #  - make file time same as latest of all merged files
    #
    st_atime = 0
    st_mtime = 0

    #
    # Get union of services from config + opts.
    # If none given on command line they will be same
    #
    opt_svc_names = group.opts.grps_svcs.get(apex_domain)
    conf_svc_names = group.opts.conf_grps_svcs.get(apex_domain)
    if is_wildcard_services(conf_svc_names or []) or is_wildcard_services(opt_svc_names or []):
        opt_svc_names = group.svcs

    all_svc_names = merge_lists(opt_svc_names, conf_svc_names)

    # sets can change order and trigger changes
    all_svc_names = sorted(all_svc_names)

    #
    # tlsa_data_rows: used to track dups
    # Could also use this and join at the end before write
    #
    group_work_dir_path = Path(group.work_dir)

    tlsa_data_rows: list[str] = []
    apex_data = f';;\n;; TLSA {apex_domain} : phase = {phase}\n;;\n'
    for svc_name in all_svc_names:
        lnames = ['curr', 'next']

        for lname in lnames:
            this_tlsa_path = group_work_dir_path / svc_name / lname / 'tlsa.rr'
            if not this_tlsa_path.is_file():
                continue

            data = read_path_text(this_tlsa_path)
            if not data:
                continue

            (atime, mtime) = file_timestamp(this_tlsa_path)
            if mtime > st_mtime:
                st_mtime = mtime
                st_atime = atime
            #
            # clean and append the new rows
            #
            header = f';;\n;; {svc_name} {lname}\n;;'
            tlsa_data_rows = _data_rows_clean(header, data, tlsa_data_rows)

    if tlsa_data_rows:
        for row in tlsa_data_rows:
            apex_data += row + '\n'
        apex_data += '\n'
    else:
        #
        # Always (re)write the file - even when empty - so TLSA records
        # are withdrawn from DNS when dane is no longer used.
        #
        apex_data += ';; No TLSA records\n'
        log(f'tlsa: apex domain: {apex_domain} has no tlsa records\n')

    #
    # Only write when content changed (keeps file time / hash stable)
    # and when there is something to say: no file and no records -> nothing to do.
    #
    apex_path = Path(apex_tlsa_path)
    if not tlsa_data_rows and not apex_path.exists():
        return True

    current = read_path_text(apex_path) if apex_path.exists() else None
    if current != apex_data:
        error: str = write_path_text_atomic(apex_data, apex_tlsa_path)
        if error:
            logs(f'Error: {error}\n')
            return False

    # set file time
    if tlsa_data_rows and st_mtime > 0:
        os.utime(apex_tlsa_path, ns=(st_atime, st_mtime))

    return True
