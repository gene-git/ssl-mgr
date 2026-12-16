# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
  group (ca or apex domain) class
"""
# pylint: disable=too-many-instance-attributes,m too-few-public-methods
from pathlib import Path

from ssl_mgr.config import (SslOpts, is_wildcard_services)
from ssl_mgr.config import services_from_group_conf_dir
from ssl_mgr.utils import Log
from ssl_mgr.dns_base import (SslDns, init_primary_dns_server, dns_file_hash)
from ssl_mgr.services import Service

# from .avail_services import available_services
from .class_tasks import TaskMgr
from .class_change import GroupChange


class GroupData():
    """
    Group is either a 'CA' or an 'Apex Domain'
    It holds a collection of services.
     - Called from ssl_mgr
     - grp_name:svcs are from command line options and passed in here
    """
    def __init__(self, grp_name: str, svcs: list[str], opts: SslOpts):
        self.okay: bool = True
        self.grp_name: str = grp_name   # If not CA this is apex_domain name
        self.apex_domain: str = grp_name
        self.opts: SslOpts = opts
        self.ssl_dns: SslDns | None = None
        self.svcs: list[str] = svcs

        # hash lets us know if anything changed
        self.tlsa_path: str = ''             # Final tlsa.<apex_domain> file
        self.tlsa_hash_before: str = ''
        self.tlsa_hash_after: str = ''
        self.tlsa_changed: bool = False
        self.cert_changed: bool = False
        self.curr_cert_changed: bool = False
        self.next_cert_changed: bool = False

        self.services: list[Service] = []
        self.work_dir: str = ''
        self.task_mgr: TaskMgr = TaskMgr(self.opts)
        self.change: GroupChange = GroupChange()

        if not grp_name:
            self.okay = False
            return

        top_dir: str = opts.top_dir
        work_dir_path = Path(top_dir) / 'certs' / grp_name
        self.work_dir = str(work_dir_path)

        #
        # DNS is only needed for apex domain groups (TLSA records need MX hosts)
        # and only if dns_primary is configured. Local CA only setups
        # don't need DNS at all.
        #
        if grp_name.lower() != 'ca' and opts.dns_primary:
            try:
                self.ssl_dns = init_primary_dns_server(opts, grp_name)
            except ValueError:
                self.ssl_dns = None

            if not (self.ssl_dns and self.ssl_dns.okay):
                Log.logs('Error: failed initialize primary dns server\n')
                self.okay = False
                return

        # check state of tlsa file
        tlsa_file = f'tlsa.{self.apex_domain}'
        tlsa_file_path = work_dir_path / tlsa_file
        self.tlsa_path = str(tlsa_file_path)
        self.tlsa_hash_before = dns_file_hash(self.tlsa_path)

        #
        # Initialize each service
        #  - services are defined in conf.d/xxx
        #  - ALL means all available services
        #
        if not svcs:
            return

        #
        # If all services, then get the fill list of available svcs
        # may be active or not
        #
        if is_wildcard_services(svcs):
            group_conf_dir: Path = Path(opts.conf_dir) / grp_name
            self.svcs = services_from_group_conf_dir(group_conf_dir)
        #
        # initialize each service
        #
        for svc_name in self.svcs:
            this_service = Service(grp_name, svc_name, self.opts, self.ssl_dns)
            if this_service.okay:
                self.services.append(this_service)
            else:
                self.okay = False
