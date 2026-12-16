# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Save config to a file
"""
from typing import Any
import os
import stat
from pathlib import Path

from .text import Msg
from .yaml import write_yaml_file


def write_config_path(header: str, data_dict: dict[str, Any], path: str | Path) -> bool:
    """
    Write data to a config file in YAML format.
    If header provided it is written before the data.
     - set permission to user,group = RW
    """
    path = Path(path)

    if not write_yaml_file(header, data_dict, path):
        Msg.msg2('Error', f' : Failed to write {path}\n', fg='red')
        return False

    file_perm = stat.S_IRUSR | stat.S_IWUSR | stat.S_IRGRP | stat.S_IWGRP
    try:
        os.chmod(path, file_perm)
    except OSError as exc:
        Msg.msg2('Warning', f' : Failed to set permissions on {path}: {exc}\n', fg='yellow')
    return True
