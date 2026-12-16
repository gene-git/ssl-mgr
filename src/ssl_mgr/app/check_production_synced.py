# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Check that production certs are same as latest "certs" output.
"""
# pylint: disable=too-many-locals
from pathlib import Path

from ssl_mgr.utils import dir_list
from ssl_mgr.utils import Log
from ssl_mgr.compare import compare_files

from .ssl_mgr_data import SslMgrData


class _Check:
    """
    share data
    """
    def __init__(self, mgr: SslMgrData):
        self.mgr: SslMgrData = mgr
        self.topdir: str = mgr.opts.top_dir
        self.have_cert_dir: bool = True

        cert_dir_path: Path = Path(self.topdir) / 'certs'
        self.cert_dir: str = str(cert_dir_path)
        self.prod_dir: str = mgr.opts.prod_cert_dir
        self.group_names: list[str] = list(mgr.groups.keys())

        self.grps_svcs: dict[str, list[str]] = {}
        self.init_groups_services()

        if not cert_dir_path.is_dir():
            self.have_cert_dir = False

    def init_groups_services(self):
        """
        Initializew group/servive names.
        """
        for group_name in self.group_names:
            self.grps_svcs[group_name] = self.mgr.groups[group_name].svcs

    def group_names_synced(self):
        """
        Check that every group is in production.
        Note: can be unused old groups so
        we check one by one.
        """
        logs = Log.logs

        group_names_prod: list[str] = _group_list(self.prod_dir)
        for group_name in self.group_names:
            if group_name not in group_names_prod:
                logs(f' Mismatch: production group missing {group_name}.\n')
                return False
        return True

    def tlsa_synced(self) -> bool:
        """
        For every <group> check :
        - <cert_dir>/<group>/tlsa.<group>
        - <prod_dir>/<group>/tlsa.<group>
        Returns True if tlsa files are all the same.
        """
        logs = Log.logs

        for group_name in self.group_names:
            grp_file = Path(self.cert_dir) / group_name / f'tlsa.{group_name}'
            prd_file = Path(self.prod_dir) / group_name / f'tlsa.{group_name}'

            same = compare_files(grp_file, prd_file, comment_char=';')
            if not same:
                logs(f' Mismatch: {grp_file}\n')
                logs(f'   vs    : {prd_file}\n')
                return False
        return True

    def certs_synced(self) -> bool:
        """
        Check curr and next are in sync.
        Note in prod curr/next are real directories
        while cert_dir they are symlinks to dated
        directories.
        """
        for group_name in self.group_names:
            grp_dir = Path(self.cert_dir) / group_name
            prd_dir = Path(self.prod_dir) / group_name

            service_names = self.grps_svcs[group_name]

            for svc_name in service_names:
                same = _check_cert_dir(grp_dir, prd_dir, svc_name, 'curr')
                if not same:
                    return False

                same = _check_cert_dir(grp_dir, prd_dir, svc_name, 'next')
                if not same:
                    return False
        return True


def check_production_synced(mgr: SslMgrData):
    """
    In event of errors, it is possible that production files:
    - certs/keys/chain
    - dns dane tlsa
    Are out of sync.
    Return True if in sync else false.

    If out of sync then need to fix - suggest running:
        sslm-mgr dev --certs-to-prod --force-server-restarts
    """
    logs = Log.logs

    logs('  Checking if production directory up to date.\n')

    # prep some data
    check = _Check(mgr)

    if not check.have_cert_dir:
        logs('    : Skipped: No cert dir. Possibly a new set up.\n')
        return True

    # list of groups must match
    if not check.group_names_synced():
        return False

    if not check.tlsa_synced():
        return False

    if not check.certs_synced():
        return False

    logs(f'{"✔":>8s}', fg='tan')
    logs(' : All good.\n')

    return True


def _group_list(group_dir: str) -> list[str]:
    """
    Return list of groups (directories) in gdir.
    Groups are always a real directory.
    """
    (_fls, group_dirs, _lnks) = dir_list(group_dir)
    return group_dirs


def _check_cert_dir(group_dir: str | Path, prod_dir: str | Path, svc_name: str, lname: str) -> bool:
    """
    Check that certs and chains are in sync
    lname is 'curr' or 'next'
    svc_name is the service name.
    """
    logs = Log.logs

    #
    # Check if dirs consistent
    #
    cdir = Path(group_dir) / svc_name / lname
    pdir = Path(prod_dir) / svc_name / lname

    cdir_exist = cdir.exists()
    pdir_exist = pdir.exists()

    #
    # both are absent -> okay
    #
    if not (cdir_exist or pdir_exist):
        return True

    #
    # one absent one is not -> not okay
    #
    if not (cdir_exist and pdir_exist):
        logs(f' Mismatch: {cdir}\n')
        logs(f'   vs    : {pdir}\n')
        return False

    #
    # both exist - check content.
    #
    files = ('privkey.pem', 'cert.pem', 'csr.pem', 'bundle.pem', 'chain.pem', 'fullchain.pem')

    for file in files:
        cert_file = Path(group_dir) / svc_name / lname / file
        prod_file = Path(prod_dir) / svc_name / lname / file

        same = compare_files(cert_file, prod_file, comment_char=';')
        if not same:
            logs(f' Mismatch: {cert_file}\n')
            logs(f'   vs    : {prod_file}\n')
            return False

    return True
