# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Read variables from conf.d/ssl-mgr.conf
"""
# pylint: disable=too-many-locals
# pylint: disable=too-many-branches
# pylint: disable=too-many-statements
from typing import (Any)
from pathlib import Path

from ssl_mgr.utils import Log
from ssl_mgr.utils import read_config_path

from .services_list import is_wildcard_services
from .services_list import services_from_group_conf_dir
from ._opts_data import SslOptsData


def read_ssl_mgr_conf(opts: SslOptsData) -> dict[str, Any]:
    """
    Read up application config
     - convert dictionary provided by toml reader
       into SslOpts class instance
    """
    conf_dir = opts.conf_dir

    conf_dir_path: Path = Path(conf_dir)
    found: bool = False
    for ext in ('yaml', 'conf'):
        conf_file = conf_dir_path / f'ssl-mgr.{ext}'
        if conf_file.is_file():
            found = True
            break

    conf_dict: dict[str, Any] = {}
    if not found:
        return conf_dict

    conf_dict = read_config_path(conf_file)
    if not conf_dict:
        return conf_dict

    #
    # [[groups]]        # array of tables
    #   domain='..'
    #   services=[...]
    #   active=..
    #
    groups = conf_dict.get('groups')
    if not groups or not isinstance(groups, list):
        Log.logs('Error: config groups missing - must be list of tables\n')
        return conf_dict

    grps_svcs = {}
    for item in groups:
        if not isinstance(item, dict):
            Log.logs(f'Warning: Config groups item must be a table : {item}\n')
            continue

        active = item.get('active')
        if not active:
            continue

        domain = item.get('domain')
        services = item.get('services')
        if domain and services and is_wildcard_services(services):
            services = services_from_group_conf_dir(conf_dir_path / domain)

        if domain and services:
            grps_svcs[domain] = services
        else:
            txt = f'domain={domain} services={services}'
            Log.logs(f'Warning: Config has bad active item : {txt}\n')

    #
    # Keeping toml globals in their own section reduces chance
    # of variable being attached to a diff section if section is
    # above globals. So we always keep globals in their own section.
    # For our code - we Map globals to top level
    #
    conf_globals = conf_dict.get('globals')

    old_renew_map: dict[str, str] = {
            'renew_expire_days': 'target_90',
            'renew_expire_days_spread': 'rand_adj_90',
            }
    conf_renew_old: dict[str, float] = {}

    if conf_globals:
        for (key, value) in conf_globals.items():
            if key in old_renew_map:
                Log.logs(f'Warning: deprecated {key}. See [renew_info] in docs\n')
                new_key = old_renew_map[key]
                conf_renew_old[new_key] = float(value)
            else:
                conf_dict[key] = value
        del conf_dict['globals']

    #
    # Conf renew
    #
    conf_renew: dict[str, float] = {}
    info = conf_dict.get('renew_info')
    if info:
        # if missing and available in old globals use old
        conf_renew = info
        for (key, value) in conf_renew_old.items():
            if not conf_renew.get(key):
                conf_renew[key] = value
    else:
        conf_renew = conf_renew_old

    conf_dict['renew_info'] = conf_renew
    conf_dict['grps_svcs'] = grps_svcs

    return conf_dict
