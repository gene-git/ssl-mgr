# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
For any non-yaml config in conf_dir update to yaml and backup the toml file
"""
from typing import Any
from pathlib import Path
from ssl_mgr.utils import Msg
from ssl_mgr.utils import get_flist_recurse
from ssl_mgr.utils import read_config_path

_SKIP_SUFFIXES = ('.swp', '.bak', '.orig', '.rej', '.md', '.rst', '.txt')


def config_update_to_yaml(conf_dir: str | Path) -> bool:
    """
    For any config file not ending in .yaml under conf_dir
    attempt to convert.
    Only issue warnings - links are ignored
    """
    Msg.msg('Updating All Configs\n', fg='tan')
    (files, links) = get_flist_recurse(conf_dir)

    for link in links:
        Msg.msg2('  Warning', f' : link skipped {link}\n', fg='yellow')

    num_failed = 0
    data: dict[str, Any] = {}
    for file in files:
        path = Path(file)
        if path.suffix == '.yaml':
            continue

        #
        # skip obvious non-config files (editor backups etc)
        #
        if path.name.startswith('.') or path.suffix in _SKIP_SUFFIXES or path.name.endswith('~'):
            Msg.msg2(f'  {"- Skip":>10s}', f' : {path}\n', fg='yellow')
            continue

        data = read_config_path(path, quiet=True)
        if data:
            Msg.msg2(f'  {"✔ Done":>10s}', f' : {path}\n', fg='green')
        else:
            num_failed += 1
            Msg.msg2(f'  {"🗙 Failed":>10s}', f' : {path}\n', fg='red')

    if num_failed:
        Msg.msg2('conf.d update', f' : {num_failed} file(s) failed - left unchanged\n', fg='red')
        return False

    Msg.msg2('conf.d update complete', ' : previous files moved to conf.d.backup\n', fg='tan')
    return True
