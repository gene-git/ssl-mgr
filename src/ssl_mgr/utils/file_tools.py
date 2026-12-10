# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
 file utils
"""
from typing import (Any)
import os
import stat
import tempfile

from .text import Msg
from .read_write import open_file
from .toml import dict_to_toml_string


def save_prev_symlink(fdir: str, orig: str):
    """
    If link exists rename to orig.prev
    If not a link then move to unique subdir
        fdir/fname -> fdir/saved.xxx/fname
    """
    if os.path.exists(orig):
        if os.path.islink(orig):
            saved = f'{orig}.prev'
        else:
            save_dir = tempfile.mkdtemp(suffix='', prefix='Saved', dir=fdir)
            basefile = os.path.basename(orig)
            saved = os.path.join(save_dir, basefile)
        os.rename(orig, saved)


def make_symlink(target: str, linkname: str):
    """
    file_symlink(target, linkname)
    Does equivalent to:  ln -s target linkname
    """
    done = False
    #
    # check if its there and correct
    # If there but wrong, remove the old link
    #
    if os.path.islink(linkname):
        targ = os.readlink(linkname)
        if targ == target:
            done = True
        else:
            os.unlink(linkname)

    if not done:
        os.symlink(target, linkname)


def write_conf_file(header: str, data_dict: dict[str, Any], path: str):
    """
    Write config file - header at top and data follows
     - set perms to user,group = RW
    """
    file_perm = stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IWGRP

    okay = True
    fobj = open_file(path, 'w')
    if fobj:
        fobj.write(header)
        conf_str = dict_to_toml_string(data_dict)
        fobj.write(conf_str)
    else:
        Msg.msg2('Failed to write', f'{path}\n', fg='red')
        okay = False

    # don't need exception check as we successfully created file above.
    os.chmod(path, file_perm)
    return okay


def dir_list(indir: str, path_type: str = 'name'
             ) -> tuple[list[str], list[str], list[str]]:
    """
    Get a list of files / directories in a directory.

    Returns a tuple of lists of files/dirs/links:

    path_type
        - 'name' returns filename
        - 'path' returns the full 'path'

    (flist, dlist, llist)
        flist = list of files
        dlist = list of dirs
        llist = list of links

    NB order care needed - symlinks are also files or dirs -
    so always check link before file or dir as we want links separated
    whether or not they point to a dir or file.
    """
    flist: list[str] = []
    dlist: list[str] = []
    llist: list[str] = []

    if not os.path.isdir(indir):
        return (flist, dlist, llist)

    try:
        scan = os.scandir(indir)
        if not scan:
            return (flist, dlist, llist)

    except OSError:
        return (flist, dlist, llist)

    for item in scan:
        file = item.name
        if path_type == 'path':
            file = item.path

        if item.is_symlink():
            llist.append(file)

        elif item.is_file():
            flist.append(file)

        elif item.is_dir():
            dlist.append(file)
    scan.close()

    return (flist, dlist, llist)


def os_chmod(path: str, perm: int) -> bool:
    """
    os.chmod with exception check
     - returns True/False if all okay/not okay
    """
    okay = True
    try:
        os.chmod(path, perm)
    except OSError:
        okay = False

    return okay


def set_restictive_file_perms(topdir: str, strict_dir: bool = False) -> bool:
    """
    Restrict permissions recursively
        user = rwX
        group = rX
        other = (if strict_dir False, then directories allow o=rX)
     where X means x if a dir
     Return True unless any os.chmod() throws exception
    """
    okay = True

    if not (os.path.exists(topdir) and os.path.isdir(topdir)):
        return okay

    file_perm_x = stat.S_IRWXU | stat.S_IXGRP | stat.S_IRGRP
    file_perm = stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP
    dir_perm = stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP
    if not strict_dir:
        # allow o=rx for non-strict directories
        dir_perm |= stat.S_IROTH | stat.S_IXOTH

    is_ok = os_chmod(topdir, dir_perm)
    if not is_ok:
        okay = False

    for (root, dirs, files) in os.walk(topdir):
        # directories
        for this_dir in dirs:
            this_path = os.path.join(root, this_dir)
            if os.path.islink(this_path):
                continue

            is_ok = os_chmod(this_path, dir_perm)
            if not is_ok:
                okay = False

        # files
        for this_file in files:
            this_path = os.path.join(root, this_file)
            if os.path.islink(this_path):
                continue

            # keep existing executable
            perms = file_perm
            if os.access(this_path, os.X_OK):
                perms = file_perm_x
            is_ok = os_chmod(this_path, perms)
            if not is_ok:
                okay = False
    return okay


def make_dir_path(path_dir: str, mode: int = -1) -> bool:
    """
    makes directory and any missing path components
      - set reasonable default, permissions (owner=rwx, group=rx, o=)
    """
    okay = True
    if mode > 0:
        dirmode = mode
    else:
        dirmode = stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP

    try:
        os.makedirs(path_dir, exist_ok=True)
        os.chmod(path_dir, dirmode)
    except OSError as _error:
        okay = False
    return okay


def touch(path: str) -> bool:
    """
    If path not existing, create it,
    Othwewise update with current time
    """
    if not os.path.exists(path):
        fob = open_file(path, 'w')
        if not fob:
            Msg.msg2('Failed to create', f'{path}\n', fg='red')
            return False
        fob.close()
    else:
        try:
            os.utime(path)
        except OSError as err:
            Msg.msg2('Failed to touch', f'{path}: {err}\n', fg='red')
            return False
    return True


def rename_backup(fpath: str, ext: str) -> bool:
    """
    Rename file fpath => fpath.ext
    Any existing fpath.ext is removed
    """
    if not fpath:
        return False

    if not ext:
        Msg.msg2('Error', f'rename_backup {fpath} missing ext\n', fg='red')
        return False

    backup = f'{fpath}{ext}'
    if os.path.exists(backup):
        try:
            os.unlink(backup)
        except OSError as err:
            Msg.msg2('Failed to unlink', f'{backup}: {err}\n', fg='red')
            return False
    try:
        os.rename(fpath, backup)
    except OSError as err:
        Msg.msg2('Failed to rename', f'{fpath} to {backup} : {err}\n', fg='red')
        return False

    return True


def get_file_time_ns(fpath: str) -> int:
    """
    Return mtime of fpath in nanosecs
    If file not found return None
    """
    try:
        fstat = os.stat(fpath)
    except OSError:
        return -1

    return fstat.st_mtime_ns


def get_flist_recurse(indir: str) -> tuple[list[str], list[str]]:
    """
    Read directory and return list of files or links (not dirs)

    If recurse is true then can only return full paths.

    :param indir: The direcory to scan
    :returns: A tuple of (list of files, list of links)
    """
    flist: list[str] = []
    llist: list[str] = []

    if os.path.islink(indir):
        llist.append(indir)
        return (flist, llist)

    if os.path.isfile(indir):
        flist.append(indir)
        return (flist, llist)

    if os.path.isdir(indir):
        try:
            scan = os.scandir(indir)
        except OSError:
            return (flist, llist)

        for item in scan:
            if item.is_file():
                flist.append(item.path)
            elif item.is_symlink():
                llist.append(item.path)
            elif item.is_dir():
                (this_flist, this_llist) = get_flist_recurse(item.path)
                flist += this_flist
                llist += this_llist
        scan.close()
    return (flist, llist)
