# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
 file utils
"""
# pylint: disable=too-many-locals, too-many-branches
import os
import stat
from pathlib import Path


def make_symlink(target: str | Path, linkname: str | Path) -> bool:
    """
    make_symlink(target, linkname) is equivalent to:
        ln -sfn target linkname
    but done atomically (new link renamed over any existing link).
    Refuses to replace something that is not a symlink.
    Returns True if link is in place.
    """
    if not (target and linkname):
        return False

    target_path = Path(target)
    linkname_path = Path(linkname)

    if linkname_path.is_symlink():
        if linkname_path.readlink() == target_path:
            return True

    elif linkname_path.exists():
        return False

    tmp_path = linkname_path.with_name(f'.{linkname_path.name}.tmp')
    try:
        tmp_path.unlink(missing_ok=True)
        tmp_path.symlink_to(target_path)
        os.replace(tmp_path, linkname_path)
    except OSError:
        return False
    return True


def dir_list(indir: str | Path, path_type: str = 'name') -> tuple[list[str], list[str], list[str]]:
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

    indir_path = Path(indir)

    if not indir_path.is_dir():
        return (flist, dlist, llist)

    try:
        with os.scandir(indir_path) as scan:
            for item in scan:
                file: str = item.path if path_type == 'path' else item.name

                if item.is_symlink():
                    llist.append(file)

                elif item.is_file():
                    flist.append(file)

                elif item.is_dir():
                    dlist.append(file)

    except OSError:
        return (flist, dlist, llist)
    return (flist, dlist, llist)


def os_chmod(path: str | Path, perm: int) -> bool:
    """
    os.chmod with exception check
     - returns True/False if all okay/not okay
    """
    try:
        os.chmod(path, perm)
    except OSError:
        return False
    return True


def set_restrictive_file_perms(topdir: str | Path, strict_dir: bool = False) -> bool:
    """
    Restrict permissions recursively
        user = rwX
        group = rX
        other = (if strict_dir False, then directories allow o=rX)
     where X means x if a dir
     Return True unless any os.chmod() throws exception
    """
    if not topdir:
        return True

    topdir_path = Path(topdir)
    if not (topdir_path.exists() and topdir_path.is_dir()):
        return True

    file_perm_x = stat.S_IRWXU | stat.S_IXGRP | stat.S_IRGRP
    file_perm = stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP
    dir_perm = stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP
    exec_perm = stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH

    if not strict_dir:
        # allow o=rx for non-strict directories
        dir_perm |= stat.S_IROTH | stat.S_IXOTH

    okay: bool = True

    if not topdir_path.is_symlink():
        if not os_chmod(topdir_path, dir_perm):
            okay = False

    for (root, dirs, files) in topdir_path.walk():
        # directories
        for this_dir in dirs:
            this_path = root / this_dir
            if this_path.is_symlink():
                continue

            if not os_chmod(this_path, dir_perm):
                okay = False

        # files
        for this_file in files:
            this_path = root / this_file
            if this_path.is_symlink():
                continue

            # keep existing executable
            perms = file_perm
            try:
                mode = this_path.stat().st_mode
                if mode & exec_perm:
                    perms = file_perm_x
            except OSError:
                okay = False
                continue

            if not os_chmod(this_path, perms):
                okay = False
    return okay


def make_dir_path(path_dir: str | Path, mode: int = -1) -> bool:
    """
    makes directory and any missing path components
      - set reasonable default, permissions (owner=rwx, group=rx, o=)
    """
    if not path_dir:
        return True

    path = Path(path_dir)
    if not str(path) or str(path) == '.':
        return True

    if mode > 0:
        dirmode = mode
    else:
        dirmode = stat.S_IRWXU | stat.S_IRGRP | stat.S_IXGRP

    try:
        path.mkdir(parents=True, exist_ok=True)
        os.chmod(path_dir, dirmode)
    except OSError as _error:
        return False
    return True


def get_file_time_ns(fpath: str | Path) -> int:
    """
    Return mtime of fpath in nanosecs
    If file not found return -1
    """
    if not fpath:
        return -1

    try:
        fstat = os.stat(fpath)
    except OSError:
        return -1

    return fstat.st_mtime_ns


def get_flist_recurse(indir: str | Path) -> tuple[list[str], list[str]]:
    """
    Read directory and return list of files or links (not dirs)

    :param indir: The directory to scan
    :returns: A tuple of (list of files, list of links)
    """
    flist: list[str] = []
    llist: list[str] = []

    indir_path = Path(indir)
    indir_str = str(indir_path)

    if indir_path.is_symlink():
        llist.append(indir_str)
        return (flist, llist)

    if indir_path.is_file():
        flist.append(indir_str)
        return (flist, llist)

    if not indir_path.is_dir():
        return (flist, llist)

    try:
        with os.scandir(indir_path) as scan:
            for item in scan:
                if item.is_symlink():
                    llist.append(item.path)

                elif item.is_file(follow_symlinks=False):
                    flist.append(item.path)

                elif item.is_dir(follow_symlinks=False):
                    (sub_flist, sub_llist) = get_flist_recurse(item.path)
                    flist.extend(sub_flist)
                    llist.extend(sub_llist)
    except OSError:
        return (flist, llist)
    return (flist, llist)
