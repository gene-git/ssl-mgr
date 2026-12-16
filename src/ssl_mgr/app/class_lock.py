# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
File locking
"""
import os
import stat
import sys
import pwd
from pathlib import Path

from lockmgr import LockMgr

from ssl_mgr.utils import Log
from ssl_mgr.crypto_hash import (lookup_hash_algo, make_hash)


def _lock_dir(euid: int) -> Path:
    """
    Directory for lock files.
     - root: /run/lock/ssl-mgr  (fallback /run/ssl-mgr)
     - user: $XDG_RUNTIME_DIR/ssl-mgr (fallback /run/user/<uid>/ssl-mgr)
    Avoids world writable /tmp where another user could pre-create the dir.
    """
    if euid == 0:
        for base in ('/run/lock', '/run'):
            if Path(base).is_dir():
                return Path(base) / 'ssl-mgr'
        return Path('/var/lock/ssl-mgr')

    runtime = os.environ.get('XDG_RUNTIME_DIR') or f'/run/user/{euid}'
    return Path(runtime) / 'ssl-mgr'


def _secure_dir(path: Path, euid: int) -> bool:
    """
    Create path (mode 0700) if needed and confirm it is a real directory
    owned by us and not writable by others.
    """
    try:
        path.mkdir(mode=0o700, parents=True, exist_ok=True)
        info = os.lstat(path)
    except OSError as exc:
        Log.logs(f'Error: lock dir {path}: {exc}\n')
        return False

    if not stat.S_ISDIR(info.st_mode):
        Log.logs(f'Error: lock dir {path} is not a directory\n')
        return False

    if info.st_uid != euid:
        Log.logs(f'Error: lock dir {path} not owned by uid {euid}\n')
        return False

    if info.st_mode & (stat.S_IWGRP | stat.S_IWOTH):
        Log.logs(f'Error: lock dir {path} is group/other writable\n')
        return False
    return True


class SslLockMgr:
    """
    file locking
     - NEVER create more than 1 lock instance with same name.
     - if need multiple locks use different locknames
    """
    # pylint: disable=too-many-instance-attributes
    def __init__(self, conf_dir: str):
        self.conf_dir = conf_dir

        self.euid = os.geteuid()
        self.username = pwd.getpwuid(self.euid)[0]
        self.mypid = os.getpid()
        self.proc_name = sys.argv[0]
        self.okay = True

        #
        # Make lockdir, and hash conf_dir to make filename
        # Use absolute conf_dir so './conf.d' from 2 places differ
        #
        lockdir = _lock_dir(self.euid)
        if not _secure_dir(lockdir, self.euid):
            self.okay = False

        conf_dir_abs = str(Path(conf_dir).resolve())
        hash_algo = lookup_hash_algo('SHA3_224')
        hashbytes = make_hash(conf_dir_abs.encode(), hash_algo)
        lockname = hashbytes.hex()[:32]
        self.lockfile = str(lockdir / lockname)

        self.lockmgr = LockMgr(self.lockfile, timeout=30.0)

    def lock_info(self):
        """ print lock info """
        log = Log.log

        attrs = ['lockfile', 'username', 'euid', 'mypid', 'proc_name']
        for attr in attrs:
            item = getattr(self, attr)
            log(f'{attr} : {item}\n')

    def acquire(self) -> bool:
        """ acquire lock """
        if not self.okay:
            return False
        return bool(self.lockmgr.acquire())

    def release(self):
        """ drop lock """
        self.lockmgr.release()

    def get_lockfile(self) -> str:
        """ return lockfile name """
        return self.lockfile
