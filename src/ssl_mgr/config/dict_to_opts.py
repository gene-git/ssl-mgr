# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Convert data dictionary to class instance
"""
# pylint: disable=too-many-instance-attributes
from typing import (Any)

from ssl_mgr.utils import Log
from ._opts_data import (SslOptsData)


def dict_to_opts(opts: SslOptsData, data_dict: dict[str, Any]):
    """
    Map config data dictionary to SslOpts class instance data
    """
    if not data_dict:
        return

    for (key, val) in data_dict.items():
        if isinstance(val, dict):
            if key in ('smtp', 'imap', 'web', 'other'):
                serv = getattr(opts, key)
                serv.from_dict(val)
                continue

            if key in ('dns',):
                dns = getattr(opts, key)
                dns.from_dict(val)
                continue

            if key == 'grps_svcs':
                setattr(opts, key, val)
                continue

            if key == 'renew_info':
                renew_info = getattr(opts, key)
                renew_info.from_dict(val)
                continue

            # ignore any unknown dictionary
            Log.logs(f'Config parser : unknown section {key} - ignored\n')
            continue

        if not hasattr(opts, key):
            Log.logs(f'Config parser : unknown setting {key} - ignored\n')
            continue
        setattr(opts, key, val)


def dict_to_opts_overrides(opts: SslOptsData, data_dict: dict[str, Any]):
    """
    Command line options override configuration files.
    data_dict only holds options explicitly given on the command line
    (see parse_options), so every one of them is re-applied after the
    config files have been read.
    """
    if data_dict:
        dict_to_opts(opts, data_dict)
