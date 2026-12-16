# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File database

top = /etc/ssl-mgr/data or /opt/Local/etc/ssl-mgr ./ when testing
group = "ca" or "example.com"
service  = ca: "ca-sub1".  client domain: "mail" "web" ...
<top_dir>
  <group>/
     <service>/
       curr -> db/<date-time>
       next -> db/<date-time>
       prev -> db/<date-time>

       db/<date-tiime1>
       db/<date-tiime2>
  work_dir = <top><group>/<service>
"""
# pylint: disable=too-many-instance-attributes,invalid-name
from pathlib import Path

from .db_data import SslDbData
from .new_next import new_next
from .next_to_curr import next_to_curr
from .init_work_dir import init_work_dir


class SslDb(SslDbData):
    """
    Manage ssl databases
    """
    def __init__(self, top_dir: str, grp_name: str, svc_name: str):
        """
        Inherit from data base class
        """
        super().__init__(top_dir, grp_name, svc_name)

        if not self.okay:
            return

        #
        # Service info directories
        #
        if not init_work_dir(self):
            self.okay = False

    def get_curr_path(self) -> str:
        """
        return where curr link points
        """
        curr_targ: str = ''
        dcurr = self.db_names.get('curr')
        if dcurr:
            curr_targ_path: Path = Path(self.db_dir) / dcurr
            curr_targ = str(curr_targ_path)
        return curr_targ

    def get_next_path(self) -> str:
        """
        return where curr link points
        """
        next_targ: str = ''
        dnext = self.db_names.get('next')
        if dnext:
            next_targ_path = Path(self.db_dir) / dnext
            next_targ = str(next_targ_path)
        return next_targ

    def get_path(self, lname) -> str:
        """
        returns path to db_name for lname ~ (curr, next)
        """
        if lname == 'curr':
            return self.get_curr_path()

        if lname == 'next':
            return self.get_next_path()

        return ''

    def new_next(self, date_str: str = '') -> bool:
        """
        Make new db/date and set next to point to it
        - allow caller to set date_str so can use
          same one for application run
        """
        if not new_next(self, date_str=date_str):
            self.okay = False
        return self.okay

    def next_to_curr(self) -> bool:
        """
        Update
            curr ==> prev
            next ==> curr
            next ==> None
        """
        if not next_to_curr(self):
            self.okay = False
        return self.okay
