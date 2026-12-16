# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File database - each service has curr/next links
which are symlinks pointing to a subdirectory using creation
date-time in the name.

top_dir = /etc/ssl-mgr/data or /opt/Local/etc/ssl-mgr ./ when testing
group = "ca" or "example.com"
service  = ca: "ca-sub1".  client domain: "mail" "web" ...

<top_dir>/
  certs/
      <group>/
         <service>/                 # <== work_dir
           curr -> db/<date-time>
           next -> db/<date-time>
           prev -> db/<date-time>

           db/<date-tiime1>
           db/<date-tiime2>

           cb/
  work_dir = <top>certs/<group>/<service>

  The cb directory is for sole use by certbot (keeps account info etc)
"""
# pylint: disable=too-many-instance-attributes,invalid-name
# pylint: disable=too-few-public-methods
from pathlib import Path

from ssl_mgr.utils import make_dir_path
from ssl_mgr.utils import Log


class SslDbData:
    """
    Manage ssl databases
    """
    def __init__(self, top_dir: str, group: str, service: str) -> None:
        self.okay: bool = True

        self.top_dir: str = top_dir
        self.group: str = group
        self.service: str = service
        self.work_dir: str = ''
        self.db_dir: str = ''
        self.cb_dir: str = ''

        self.link_names: tuple[str, str] = ('curr', 'next')
        self.db_names: dict[str, str] = {}

        # basic directory check
        logs = Log.logs
        if not (top_dir and group and service):
            txt = f'top_dir ({top_dir}) group ({group}) service ({service})'
            logs(f'SslDb requires: {txt}\n')
            self.okay = False
            return

        #
        # work_dir
        #
        work_dir_path = Path(top_dir) / 'certs' / group / service
        self.work_dir = str(work_dir_path)

        if work_dir_path.exists():
            if not work_dir_path.is_dir():
                logs(f'SslDb: must be a directory: {self.work_dir}\n')
                self.okay = False
                return
        else:
            if not make_dir_path(work_dir_path):
                self.okay = False
            # is_okay = make_dir_path(self.work_dir)
            # if not is_okay:
