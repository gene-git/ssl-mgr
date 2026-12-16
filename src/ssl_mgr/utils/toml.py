# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
    toml file tools
    needs python >= 3.11
"""
from typing import (Any)
from pathlib import Path
import tomllib as toml

from .read_path import read_path_text


def _dict_remove_none(dic: dict[str, Any]) -> dict[str, Any]:
    """
    Rmoves keys with None values
    returns copy of dictionary
    """
    clean: dict[str, Any] = {}
    if not dic:
        return clean

    for key, val in dic.items():
        if val is not None:
            if isinstance(val, dict):
                new_val = _dict_remove_none(val)
                if new_val:
                    clean[key] = new_val
            else:
                clean[key] = val
    return clean


def read_toml_file(fpath: str | Path) -> dict[str, Any]:
    """
    read toml file and return a dictionary
    """
    this_dict: dict[str, Any] = {}
    path = Path(fpath)
    if path.exists():
        content: str | None = read_path_text(path)
        if content:
            try:
                this_dict = toml.loads(content)
            except toml.TOMLDecodeError:
                this_dict = {}
    return this_dict
