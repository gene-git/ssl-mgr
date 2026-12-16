# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
ssl-mgr application command line options
options:
 - Application works on one or more group-service pairs.
 - Doing multiples, allows a single DNS update which is more efficient.
 - group services pairs are passedon command line:
   group[:service1,service_2,...] group2[:...

Services are required - special service 'ALL' means all
available services will be processed

configs are ServiceConf files locatd in:
  <top_dir>/conf.d/<group>/<service>

"""
# pylint: disable=too-many-instance-attributes
# pylint: disable=too-few-public-methods
from typing import Any
from pathlib import Path
import os
from dataclasses import (dataclass, field)

from ssl_mgr.utils import Log
from ssl_mgr.db import get_conf_dir

from .class_cainfo import CAInfos
from .renew_info import RenewInfo


#
# Data Classes for server and dns
#
@dataclass
class ConfSvcDep:
    """ servers depend on 1 or more of these to trigger restart """
    domain: str = ''
    services: list[str] = field(default_factory=list)


@dataclass
class ConfServ:
    """ data for a server type (smtp, imap, web, other) """
    servers: list[str] = field(default_factory=list)
    depends: list[str] = field(default_factory=list)
    svc_depends: list[ConfSvcDep] = field(default_factory=list)
    restart_cmd: list[str] = field(default_factory=list)
    server_dir: str = ''
    skip_prod_copy: bool = False     # testing or if server gets via NFS

    def from_dict(self, data_dict: dict[str, Any]):
        """
        Parse dictionary and save values
        """
        for (key, val) in data_dict.items():
            if not hasattr(self, key):
                Log.logs(f'Warning: config: unknown server setting {key} - ignored\n')
                continue

            if key == 'svc_depends':
                #
                # list of [domain, [svc1, svc2, ...]] - one ConfSvcDep each
                #
                self.svc_depends = []
                for item in val or []:
                    if not isinstance(item, (list, tuple)) or len(item) != 2:
                        Log.logs(f'Warning: svc_depends item must be [domain, [services]] : {item}\n')
                        continue
                    (domain, services) = item
                    if isinstance(services, str):
                        services = [services]
                    self.svc_depends.append(ConfSvcDep(domain=str(domain), services=list(services)))

            elif key == 'restart_cmd' and isinstance(val, str):
                setattr(self, key, [val] if val else [])
            else:
                setattr(self, key, val)


@dataclass
class ConfDns:
    """ data for dns """
    restart_cmd: list[str] = field(default_factory=list)
    acme_dir: str = ''
    tlsa_dirs: list[str] = field(default_factory=list)
    depends: list[str] = field(default_factory=list)
    # svc_depends: list[ConfSvcDep] = field(default_factory=list)
    skip_prod_copy: bool = False

    def from_dict(self, data_dict: dict[str, Any]):
        """
        Parse dictionary and save values
        """
        for (key, val) in data_dict.items():
            if not hasattr(self, key):
                Log.logs(f'Warning: config: unknown dns setting {key} - ignored\n')
                continue

            if key in ('restart_cmd', 'tlsa_dirs') and isinstance(val, str):
                setattr(self, key, [val] if val else [])
            else:
                setattr(self, key, val)


def _top_dir(conf_dir: str) -> str:
    """
    top_dir has
      conf.d -  has ca-info.conf, directories with domains,  local ca configs
      certs  - has all certs and keys
    """
    top_dir = ''
    if conf_dir:
        top_dir = str(Path(conf_dir).parent)
    return top_dir


class SslOptsData:
    """
    Input options/config data for ssl manger.
    - Options that may override the config file (ssl-mgr.yaml)
      --min-roll-mins
      --clean-keep
      grps_svcs / groups and services
    """
    def __init__(self):
        self.okay: bool = True
        self.conf_dir: str = get_conf_dir()
        self.top_dir: str = _top_dir(self.conf_dir)

        # options
        self.verb: bool = False
        self.debug: bool = False
        self.test: bool = False
        self.style: str = ''
        self.force: bool = False
        self.force_server_restarts: bool = False
        self.reuse: bool = False          # reuse curr/{key,csr}
        self.dry_run: bool = False
        self.config_update: bool = False

        # task command options
        self.status: bool = False
        self.new_csr: bool = False
        self.new_keys: bool = False
        self.new_cert: bool = False

        # renew timing - defaults unless config has renew_info
        # (renew_expire_days / _spread are migrated to renew_info target_90 / rand_adj_90)
        self.renew_info: RenewInfo = RenewInfo()
        self.renew_info.from_dict({})

        self.copy_csr: bool = False
        self.clean_keep: int = 10
        self.clean_all: bool = False
        self.next_to_curr: bool = False
        self.cert: bool = False
        self.renew: bool = False
        self.roll: bool = False
        self.min_roll_mins: int = 90
        self.certs_to_prod: bool = False
        self.dns_refresh: bool = False
        self.root_privs: bool = os.geteuid() == 0

        # config overrides these - may need longer delay
        self.dns_check_delay: int = 240
        self.dns_xtra_ns: list[str] = ['1.1.1.1', '8.8.8.8',
                                       '9.9.9.9', '208.67.222.222']

        self.post_copy_cmd: list[list[str]] = []

        self.groups: dict[str, list[dict[str, Any]]] = {}
        self.dns_primary: dict[str, list[dict[str, str | int]]] = {}

        # Current list
        self.dns: ConfDns = ConfDns()
        self.smtp: ConfServ = ConfServ()
        self.imap: ConfServ = ConfServ()
        self.web: ConfServ = ConfServ()
        self.other: ConfServ = ConfServ()

        # what to do tasks on
        self.grps_svcs: dict[str, list[str]] = {}

        self.sslm_auth_hook: str = '/usr/lib/ssl-mgr/sslm-auth-hook'

        self.prod_cert_dir: str = '/etc/ssl-mgr/prod-certs'
        self.logdir: str = '/var/log/ssl-mgr'

        # number of old certbot logs kept in <logdir>/letsencrypt
        # (certbot --max-log-backups - certbot's own default is 1000)
        self.certbot_log_keep: int = 20

        #
        # Read ca-info.conf for Certificate authority info on all CAs
        #
        self.ca_infos: CAInfos  # (self.top_dir)
