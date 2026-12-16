# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Tools
"""
from pathlib import Path
from typing import (Any)

from ssl_mgr.utils import Log
from ssl_mgr.utils import read_config_path
from ssl_mgr.utils import get_file_time_ns

from .dane_tls import DaneTls
from .service_conf_data import (ServiceConfData)


type SvcSubClass = ServiceConfData.X509 | ServiceConfData.KeyOpts | ServiceConfData.CA

_DEPRECATED_KEYS = ('renew_expire_days', 'renew_expire_days_spread')


def _do_subclass(svc: ServiceConfData, key: str, val: dict[str, Any]) -> bool:
    """
    Handle subclasses:
     X509, KeyOpts and CA,

    Returns True if key is one of these (and sub class was updated) else False.

    Note: sub_svc is svc.<key_lower>
          So updating sub_svc updates svc itself.
    """
    sub_svc: SvcSubClass | None = None

    if key == 'X509':
        sub_svc = svc.x509

    elif key == 'KeyOpts':
        sub_svc = svc.keyopts

    elif key == 'CA':
        svc.ca = svc.CA()
        sub_svc = svc.ca

    if sub_svc is None:
        return False

    known = vars(sub_svc)
    for (subkey, subval) in val.items():
        if subkey not in known:
            Log.logs(f'  Warning: {svc.group}/{svc.service}: unknown {key} item "{subkey}" ignored\n')
            continue
        if subkey in ('rsa_bits', 'sign_end_days') and isinstance(subval, str):
            subval = int(subval)
        if subkey == 'sans' and subval is None:
            subval = []
        setattr(sub_svc, subkey, subval)
    return True


def _parse_dane_tls(dane_config: list[list[str | int]] | list[dict[str, int | str]],
                    svc: ServiceConfData) -> bool:
    """
    Parse the dane_tls key in config. The value cna be in 2 different formats:
    a) older list[list]
    b) newer list[dict[str, Any]]

    Result is list[DaneTls] which is saved to svc.dane_tls
    Returns True if all is well else False
    """
    dane_tls_list: list[DaneTls] = []

    for item in dane_config:
        one = DaneTls()
        # old uses list - can we delete?
        if isinstance(item, list):
            if not one.from_list(item):
                return False
            dane_tls_list.append(one)

        if isinstance(item, dict):
            if not one.from_dict(item):
                return False
            dane_tls_list.append(one)

    svc.dane_tls = dane_tls_list
    return True


def _dict_to_ssl_svc(svc: ServiceConfData, dic: dict[str, Any]) -> bool:
    """
    dic is read in from yaml input file and mapped
    into instance of ServiceConf.
    keys 'Org', 'Ca' and 'Dane' are mapped to corresponding class
    """
    logs = Log.logs

    if not dic or not isinstance(dic, dict):
        logs('Error - missing dict - cannot map input to class\n')
        return False

    for (key, val) in dic.items():
        #
        # sub classes X509, KeyOpts, CA
        #
        # key_low = key.lower()
        if isinstance(val, dict):
            if _do_subclass(svc, key, val):
                continue
            logs(f'  Warning: {svc.group}/{svc.service}: unknown section "{key}" ignored\n')
            continue

        #
        # dane_tls map to list[DaenTls]
        #
        if key == 'dane_tls' and isinstance(val, list):
            if not _parse_dane_tls(val, svc):
                logs('Error', fg='red')
                logs(' : parsing Dane TLS config\n')
                return False
            continue

        #
        # all other variables (must be known)
        #
        if key in _DEPRECATED_KEYS:
            logs(f'  Note: {svc.group}/{svc.service}: "{key}" is no longer used (see renew_info)\n')
            continue

        if not hasattr(svc, key) or key in ('opts', 'x509', 'keyopts', 'ca'):
            logs(f'  Warning: {svc.group}/{svc.service}: unknown item "{key}" ignored\n')
            continue
        setattr(svc, key, val)
    return True


def _check_svc(svc: ServiceConfData, svc_dict: dict[str, Any]) -> bool:
    """
    group is directory name and field in file
    service is filename and field in file.
    Check they are consistent
    We want them in both places to minimized human error from copy/edit.
    """
    group_file = svc_dict.get('group')
    svc_file = svc_dict.get('service')

    logs = Log.logs

    if not group_file:
        logs('  svc file missing "group"\n')
        return False

    if not svc_file:
        logs('  svc file missing "service"\n')
        return False

    if group_file != svc.group:
        logs(f'  svc group {group_file} expecting {svc.group}\n')
        return False

    if svc_file != svc.service:
        logs(f'  svc service {svc_file} expecting {svc.service}\n')
        return False

    return True


def read_svc(svc: ServiceConfData, top_dir: str, grp_name: str, svc_name: str) -> bool:
    """
    read svc from file
     - yaml format
    """
    svc.group = grp_name
    svc.service = svc_name
    svc.file = svc_name

    logs = Log.logs

    group_path: Path = Path(top_dir) / 'conf.d' / grp_name

    found: bool = False
    path: Path = group_path
    for ext in ('.yaml', ''):
        path = group_path / f'{svc.file}{ext}'
        if path.is_file():
            found = True
            break

    if not found:
        logs(f'Error: Failed to find svc file : {path}\n')
        return False

    svc_dict = read_config_path(path)
    if not svc_dict:
        logs(f'Error: Failed to read svc file : {path}\n')
        return False

    # before mapping svc dict into instance variables - check ok
    if not _check_svc(svc, svc_dict):
        return False

    if not _dict_to_ssl_svc(svc, svc_dict):
        logs(f'Error: Failed to parse svc file : {path}\n')
        return False
    svc.ftime_ns = get_file_time_ns(path)
    return True
