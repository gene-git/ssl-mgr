# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Initialize db for service name
"""
# pylint: disable=too-many-instance-attributes,invalid-name
from pathlib import Path

from ssl_mgr.utils import make_dir_path
from ssl_mgr.utils import Log

from .db_data import SslDbData


def _get_link_targ(link: Path) -> Path | None:
    """
    if link exists find what it points to
    """
    if not link.exists():
        return None

    logs = Log.logs
    if not link.is_symlink():
        logs(f'Warning {link} not a symlink\n')
        return None

    link_targ: Path = link.readlink()
    return link_targ


def init_work_dir(db: SslDbData) -> bool:
    """
    Set up work_dir ~ top_dir/certs/group/service
    """
    #
    # db holds our own data (certs, keys, etc)
    #
    work_dir_path: Path = Path(db.work_dir)
    db_dir_path: Path = work_dir_path / 'db'

    if not db_dir_path.exists():
        make_dir_path(db_dir_path)
    db.db_dir = str(db_dir_path)

    #
    # cb is given to certbot to do whatever it wants
    #
    cb_dir_path: Path = work_dir_path / 'cb'
    if not cb_dir_path.exists():
        make_dir_path(cb_dir_path)
    db.cb_dir = str(cb_dir_path)

    #
    # If existing symlinks (curr, next) get target directory
    # they point to.
    #  - db_names['curr'] -> <date-time>
    #  - db_names['next'] -> <date-time>
    #
    db.link_names = ('curr', 'next')
    db.db_names = {}

    for lname in db.link_names:
        db.db_names[lname] = ''
        lname_path: Path = work_dir_path / lname

        link_targ: Path | None = _get_link_targ(lname_path)

        if link_targ:
            db.db_names[lname] = link_targ.name

    return True
