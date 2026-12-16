# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Check if an LE account exists
"""
from pathlib import Path

from ssl_mgr.utils import dir_list


def acct_registered(cb_dir: str | Path, staging: bool = False) -> bool:
    """
    Determine if have LE account
    (can always pass down reg info)
    cb_dir=./group/service/cb
    Check for presence of
       <cb_dir>/<domain>/accounts/acme-v02.api.letsencrypt.org/directory/???
         meta.json, private_key.json
    """
    if staging:
        stage = '-staging'
    else:
        stage = ''
    #
    # See:
    # - RFC 8555
    # - https://letsencrypt.org/docs/acme-protocol-updates/
    #
    url_lets = f'acme{stage}-v02.api.letsencrypt.org'

    dir_1 = Path(cb_dir) / 'accounts' / url_lets / 'directory'
    if not dir_1.is_dir():
        return False

    #
    # get list of fingerprint dirs - account details under that
    #
    (_files, fp_dirs, _links) = dir_list(dir_1, path_type='path')
    if not fp_dirs:
        return False

    for fpd in fp_dirs:
        meta = Path(fpd) / 'meta.json'
        pkey = Path(fpd) / 'private_key.json'
        if meta.exists() and pkey.exists():
            return True
    return False
