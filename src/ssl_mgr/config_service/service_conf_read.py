# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Tools
"""
import os
from typing import (Any)

from ssl_mgr.utils import Log
from ssl_mgr.utils import read_toml_file
from ssl_mgr.utils import get_file_time_ns

from .dane_tls import DaneTls
from .service_conf_data import (ServiceConfData)


type SvcSubClass = (ServiceConfData.X509 | ServiceConfData.KeyOpts
                    | ServiceConfData.CA
                    )


def _do_subclass(svc: ServiceConfData, key: str, val: dict[str, Any]) -> bool:
    """
    Handle subclasses:
     X609, KeyOPts and CA,

    Returns True if sub class updated else False.

    Note: sub_svc is svc.<key_lower>
          So updating sub_svc updates svc itsef.
    """
    sub_svc_updated: bool = False

    sub_svc: SvcSubClass | None
    key_low = key.lower()

    if key in ('X509', 'KeyOpts'):
        sub_svc = getattr(svc, key_low)

    elif key == 'CA':
        svc.ca = svc.CA()
        sub_svc = svc.ca

    if sub_svc:
        #
        # Fill sub class from sub dictionary
        #
        sub_svc_updated = True
        for (subkey, subval) in val.items():
            if subkey == 'rsa_bits' and isinstance(subval, str):
                subval = int(subval)
            setattr(sub_svc, subkey, subval)
    return sub_svc_updated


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
    dic is read in from toml input file and mapped
    into instance of ServiceConf.
    keys 'Org', 'Ca' and 'Dane' are mapped to corresponding class
    """
    logger = Log()
    logs = logger.logs

    if not dic or not isinstance(dic, dict):
        logs('Error - missing dict - cannot map input to class\n')
        return False

    for (key, val) in dic.items():
        #
        # sub classes X509, KeyOpts, CA
        #
        # key_low = key.lower()
        if isinstance(val, dict):
            sub_svc_updated = _do_subclass(svc, key, val)
            if sub_svc_updated:
                # install it (already installed)
                # setattr(svc, key_low, sub_svc)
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
        # all other variables
        #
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

    logger = Log()
    logs = logger.logs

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


def read_svc(svc: ServiceConfData,
             top_dir: str,
             grp_name: str,
             svc_name: str,
             ) -> bool:
    """
    read svc from file
     - toml format
    """
    svc.group = grp_name
    svc.service = svc_name
    svc.file = svc_name

    logger = Log()
    logs = logger.logs

    path = os.path.join(top_dir, 'conf.d', grp_name, svc.file)
    svc_dict = read_toml_file(path)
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
