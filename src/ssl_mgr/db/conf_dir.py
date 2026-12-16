# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Config directory
"""
import os
from pathlib import Path
from ssl_mgr.utils import Msg


def get_conf_dir() -> str:
    """
    Returns the current config dir
        Locate conf.d in first of:
          $SSL_MGR_TOPDIR, ./, /etc/ssl-mgr
    """
    top_dirs: list[str] = []
    env_topdir = os.environ.get('SSL_MGR_TOPDIR')
    if env_topdir:
        top_dirs.append(env_topdir)
    top_dirs += ['./', '/etc/ssl-mgr/']

    conf_dir = ''
    conf_name = 'conf.d'
    for this_dir in top_dirs:
        conf_dir_path = Path(this_dir) / conf_name
        if conf_dir_path.is_dir():
            conf_dir = str(conf_dir_path)
            break

    if env_topdir and not (Path(env_topdir) / conf_name).is_dir():
        Msg.msg2('Warning', f' : SSL_MGR_TOPDIR={env_topdir} has no conf.d - ignored\n', fg='yellow')

    if not conf_dir:
        Msg.msg2('Error', ' : Failed to find conf.d dir\n', fg='red')
    return conf_dir
