# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
'''
Generate list of services in a directory
 - used when services config set to "*"
'''
from typing import Any
from pathlib import Path

from ssl_mgr.utils import dir_list
# from ssl_mgr.utils import read_path_text
from ssl_mgr.utils import read_yaml_file


def is_wildcard_services(services: str | list[str]) -> bool:
    """
    Check if wild card (* or ALL)
    """
    if not services:
        return False

    if isinstance(services, list):
        for item in services:
            if item in ('*', 'ALL'):
                return True
    elif services in ('*', 'ALL'):
        return True
    return False


def check_is_service(path: Path) -> bool:
    """
    Check file is a service config (yaml format) file
    """
    keys = ['name', 'group', 'service', 'KeyOpts', 'X509']
    num_needed = len(keys)

    content: dict[str, Any] = read_yaml_file(path, quiet=True)
    if not content:
        return False

    num_found: int = 0
    for key in keys:
        if key in content:
            num_found += 1

    if num_found == num_needed:
        return True
    return False


def _service_name_from_filename(filename: str | Path) -> str:
    """
    Service filenames: <name>.yaml
    """
    path = Path(filename)
    if path.suffix == '.yaml':
        path = path.with_suffix('')
    return str(path)


def services_from_group_conf_dir(group_conf_dir: str | Path) -> list[str]:
    '''
    Generate list of service configs located in conf_dir/group_dir/
    '''
    service_names: list[str] = []
    group_conf_dir_path = Path(group_conf_dir)

    (files, _dirs, _links) = dir_list(group_conf_dir_path, path_type='name')
    if not files:
        return service_names

    #
    # Determine if file is a service config
    # TODO: After all users on version 9.x+, then can skip check for name.yanl
    #
    for file in files:
        path = group_conf_dir_path / file
        if check_is_service(path):
            service_name = _service_name_from_filename(file)
            service_names.append(service_name)
    return service_names
