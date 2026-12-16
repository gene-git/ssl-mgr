# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
# ? Split this up and delegate down to group
"""
clean up unused older data from <grp>/<svc>/db/xxx
"""
# pylint: disable=too-many-locals,too-many-nested-blocks
from pathlib import Path
import re

from ssl_mgr.utils import dir_list
from ssl_mgr.utils import Log
from ssl_mgr.utils import remove_path

from .ssl_mgr_data import SslMgrData


def _mtime_ns_or_zero(path: Path) -> int:
    """ helper to sort list of Paths """
    try:
        return path.stat().st_mtime_ns
    except OSError:
        return 0


def _clean_one(num_keep: int, db_dir_path: Path, dlist: list[str]):
    """
    clean up dirs from the directory:
       db_dir = topdir/group/service/db/
    Using list of candidate directories:
       dlist
    """
    if len(dlist) <= num_keep:
        return

    log = Log.log

    #
    # make list of paths and sort newest to oldest
    #
    plist: list[Path] = [db_dir_path / adir for adir in dlist]
    plist.sort(key=_mtime_ns_or_zero, reverse=True)

    #
    # Older ones get removed
    #
    plist = plist[num_keep:]

    log(f'Cleaning {db_dir_path}\n')
    for item in plist:
        log(f'    {item}\n')
        if not remove_path(item):
            log(f' Error removing {item}\n')


def filter_candidate_dirs(grp_dir: str | Path, svc: str, all_cands: list[str]) -> list[str]:
    """
    Given list of candidate db directories (all_cands),
    Filter the list to those viable candidates
     - must have name in correct data format
     - must not be pointed to by symlinks curr/next/prev
    """
    log = Log.log

    group_dir_path: Path = Path(grp_dir)
    svc_dir_path: Path = group_dir_path / svc

    #
    # DB dir names are: yyyymmdd-hh:mm:ss
    #  - regex to check right date format
    #
    dirname_re = r'^[\d]{8}\-[\d]{2}:[\d]{2}:[\d]{2}$'
    dir_re = re.compile(dirname_re)

    #
    # Get list of target dirs pointed to by curr/next/prev symlinks
    #  -> link_targs
    # Do not delete db/<link_targ>
    #
    links_to_skip = ('curr', 'next', 'prev')
    link_targs = []
    for link in links_to_skip:
        #
        # link_targ := dir pointed to by this link
        #
        link_path = svc_dir_path / link
        if link_path.is_symlink():
            link_targs.append(link_path.readlink().name)

    #
    # Filter the list
    #  - all_cands -> ok_cands
    #
    good_cands: list[str] = []
    for cand in all_cands:
        #
        # skip any link targets
        #
        if cand in link_targs:
            continue

        #
        # skip if name not correct date format
        #
        name_format = dir_re.match(cand)
        if not name_format:
            log(f'Unexpected dir {svc_dir_path}/db/{cand}\n')
            continue
        good_cands.append(cand)

    return good_cands


def cleanup(ssl_mgr: SslMgrData):
    """
    Remove old database directories from :
       top_dir/certs/<group>/service/db/xxx

    Skip any pointed to by symlinks:
      {curr, next, prev}

    Targets
        ssl_mgr.opts.gprs_svcs
    unless do_all is set, in which case every group/service is cleaned up
    """
    top_dir_path = Path(ssl_mgr.opts.top_dir)
    cert_dir_path = top_dir_path / 'certs'
    conf_dir_path = top_dir_path / 'conf.d'     # aka opts.conf_dir

    num_keep: int = ssl_mgr.opts.clean_keep
    do_all: bool = ssl_mgr.opts.clean_all

    log = Log.log

    log('Cleaning older database files\n')

    #
    # list of groups/services to clean
    #
    services: dict[str, list[str]] = ssl_mgr.opts.grps_svcs
    if do_all:
        services = {}

        (_fls, group_dirs, _lnks) = dir_list(cert_dir_path, path_type='path')
        for this_group in group_dirs:
            this_group_path: Path = Path(this_group)
            this_group_name = this_group_path.name

            #
            # Check known in conf.d/xxx
            #
            this_group_config_path = conf_dir_path / this_group_name
            if not this_group_config_path.is_dir():
                continue
            #
            # List of services for this group
            #
            (_fls, svcs, _lnks) = dir_list(this_group_path, path_type='name')
            if svcs:
                services[this_group_name] = svcs
    #
    # clean up each group,service pair
    #
    for (this_group, svcs) in services.items():
        this_group_path = cert_dir_path / this_group
        for svc in svcs:
            db_dir_path = this_group_path / svc / 'db'

            #
            # candidates for this group/svc are the dated dirs
            # certs/group/service/db/<date-time>/
            #
            candidate_dirs: list[str] = []
            if db_dir_path.is_dir():
                [_fls, date_time_dirs, _lnks] = dir_list(db_dir_path)
                if not date_time_dirs:
                    continue

                good_ones = filter_candidate_dirs(this_group_path, svc, date_time_dirs)
                if good_ones:
                    candidate_dirs.extend(good_ones)

            _clean_one(num_keep, db_dir_path, candidate_dirs)
