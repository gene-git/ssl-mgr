# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Push curr keys/certs to designated directory
"""
# pylint: disable=duplicate-code, too-many-locals
from pathlib import Path

from pyconcurrent import run_prog

from ssl_mgr.utils import make_dir_path
from ssl_mgr.utils import remove_path
from ssl_mgr.utils import Log

from ._service_data import ServiceData


def service_to_production(svc: ServiceData, prod_svc_dir: str | Path) -> bool:
    """
    Keys/certs are copied to prod_svc_dir
     - saved to: <svc_dir>/<service>/xxx.pem
     - we copy curr and next but only curr is used of course.
       duing roll we advertise curr/next in tlsa so doesn't hurt to copy
       both. After the roll - then prod curr will be updated and next is
       left and is actually then identical to the new curr
       If dont want this just copy 'curr'.
    """
    opts = svc.opts
    prod_svc_dir_path = Path(prod_svc_dir)

    if not prod_svc_dir_path.exists():
        if not make_dir_path(prod_svc_dir):
            return False

    logs = Log.logs

    logs(f'  {svc.svc_name} :\n', fg='cyan2')

    for lname in svc.db.link_names:
        db_name = svc.db.db_names[lname]

        dst_path: Path = prod_svc_dir_path / lname
        dst_path = dst_path.resolve()

        if not db_name:
            # remove lname from production
            # Need to stay in sync.
            if not remove_path(dst_path):
                logs(f'**warning** - error removing {dst_path}\n')
            continue

        #
        # copy contents to production
        # - use trailing "/" on source and destination so
        #   refer to dir content.
        #
        db_dir_path = Path(svc.db.db_dir) / db_name
        db_dir_path = db_dir_path.resolve()

        src = str(db_dir_path) + '/'
        dst = str(dst_path) + '/'

        pargs = ['/usr/bin/rsync', '-a', '--delete', '--mkpath', src, dst]

        if opts.debug:
            logs(f'    {pargs}\n')
        else:
            logs(f'    {lname}', fg='magenta3')
            logs(f' {db_name}\n')

            (ret, _out, err) = run_prog(pargs, verb=True)
            if ret != 0:
                logs(f'    Error: rsync {src} -> {dst} : {err}\n')
                return False
    return True
