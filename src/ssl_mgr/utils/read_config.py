# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Read a config file
"""
from typing import Any
from pathlib import Path

from .text import Msg
from .yaml import read_yaml_file
# from .yaml import write_yaml_file
from .toml import read_toml_file
from .rename_path import rename_path
from .write_config import write_config_path
from .utils import current_date_time_str


def read_config_path(path: str | Path, quiet: bool = False) -> dict[str, Any]:
    """
    Read config file.  Deafult is YAML.
    All yaml configs end in ".yaml"
    If file is not yaml it is converted to yaml, aved
    and the old toml file is moved under top_dir/conf.d.backup

    Means path, path.parent and top_dir must be writable

    If file is not a yaml file - then try reading as toml.
    If toml file - update the dictionary (dane_tls changed from
    list to dictionary) and save as yaml.

    Move the toml file to backup config dir.

    Paths:
        path = [/a/b/c/]conf.d/[x/y/z]/<name>

    Check for name as:
    YAML:
      - <file>.yaml

    TOML:
      - <file>      -> <file>.yaml
      - <file>.conf -> <file>.yaml

    the quiet option is used by config_update_to_yaml as it displays
    the files.
    """
    path = Path(path)

    data_dict: dict[str, Any] = {}

    #
    # YAML: never fall through to TOML conversion for a .yaml file.
    #
    if path.suffix == '.yaml':
        data_dict = read_yaml_file(path, quiet=quiet)
        if not data_dict and not quiet:
            Msg.msg2('Error', f' : Failed to read config (empty or invalid): {path}\n', fg='red')
        return data_dict

    #
    # Older TOML file -> convert
    #
    path_yaml: Path = path
    if path_yaml.suffix == '.conf':
        path_yaml = path_yaml.with_suffix('.yaml')
    else:
        path_yaml = path_yaml.with_name(f'{path_yaml.name}.yaml')

    data_dict = read_toml_file(path)
    if not data_dict:
        if not quiet:
            Msg.msg2('Error', f' : Failed to read config (not valid TOML): {path}\n', fg='red')
        return data_dict

    if not quiet:
        Msg.msg2('Note', f' : Updating config : {path_yaml}\n', fg='cyan1')

    _dict_update(data_dict)

    (has_conf_d, path_backup) = _backup_path(path)
    if not has_conf_d:
        Msg.msg2('Warning', ' : "conf.d" missing from config path - not converted\n', fg='yellow')
        return data_dict

    now: str = current_date_time_str()
    header: str = f'#\n# Auto Converted on {now}\n#\n'

    #
    # Only move the original after the new file was written
    #
    if write_config_path(header, data_dict, path_yaml):
        if rename_path(path, path_backup) is None:
            Msg.msg2('Warning', f' : failed to move {path} to {path_backup}\n', fg='yellow')

    return data_dict


def _backup_path(path: Path) -> tuple[bool, Path]:
    """
    The Backup path has "conf.d" replaced by "conf.d.backup"
    :return: Tuple of (success/fail, backup_path)
    """
    parts: list[str] = list(path.parts)
    try:
        idx = parts.index('conf.d')
        parts[idx] = 'conf.d.backup'
        return (True, Path(*parts))
    except ValueError:
        return (False, path)


def _dane_tls_updates(items: list[list[str]]) -> list[dict[str, int | str]]:
    new_items: list[dict[str, int | str]] = []

    for item in items:
        if isinstance(item, dict):
            # already new format
            new_items.append(item)
            continue
        num = len(item)
        if num < 5:
            Msg.msg2('Warning', 'dane_tls_update: bad or missing data\n', fg='yellow')
            continue

        new: dict[str, int | str] = {}
        new['port'] = int(item[0])
        new['proto'] = item[1]
        new['usage'] = int(item[2])
        new['selector'] = int(item[3])
        new['match_type'] = int(item[4])
        if num > 5:
            new['subtype'] = item[5]
        new_items.append(new)
    return new_items


def _dict_update(conf_dict: dict[str, Any]):
    """
    Walk the dictionary and inplace update:
        dane_tls = list[list[str]]
        to
        dane_tls = list[dict[str, int | str]]
        port: int <- elem[0]
        proto: str <- elem[1]
        usage: int <- elem[2]
        selector: int <- elem[3]
        match_type: int <- elem[4]
        subtype: str <- elem[5]
    """
    for (k, v) in conf_dict.items():
        if k == 'dane_tls' and isinstance(v, list):
            conf_dict[k] = _dane_tls_updates(v)
        elif isinstance(v, dict):
            _dict_update(v)
