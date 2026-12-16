# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2022-present Gene C <arch@sapience.com>
"""
yaml helper functions
- yaml handles None values as "null"
- we can keep or strip from dictionary
"""
# pylint: disable=duplicate-code
from typing import (Any)
from io import StringIO
from pathlib import Path
from ruamel.yaml import (YAML, YAMLError)

from .write_atomic import write_path_text_atomic
from .read_path import read_path_text
from .text import Msg


def dict_to_yaml_string(dic: dict[str, Any]) -> str:
    """
    Returns a yaml formatted string from a dictionary
     - Configure indentation:
        - mapping: indent of block mappings (dictionaries)
        - sequence: indent of block sequences (lists)
        - offset: offset of the dash '-' within the sequence indentation
    """
    #
    # Output Controls:
    # - flow_style :
    #     False (Default): Forces all collections to use block style.
    #     True: Forces all collections to use JSON-style flow, with brackets and braces.
    #     None: Uses flow style for simple collections (only scalar values) and
    #           block style for nested collections.
    #     round_trip_mode: Preserves the existing flow/block style of the input YAML,
    #           which is the primary feature of ruamel.yaml.
    #     Individual Flow Control: To force a specific list or dictionary to be in flow style
    #           while others remain in block, set_flow_style() can be applied to specific
    #           CommentedSeq or CommentedMap objects.
    #
    flow_style: bool | None = False
    txt: str = ''

    clean_dict = dic.copy()

    yaml = YAML()
    try:
        yaml.explicit_start = True
        yaml.indent(mapping=2, sequence=4, offset=2)
        yaml.default_flow_style = flow_style

        with StringIO() as string_stream:
            yaml.dump(clean_dict, string_stream)
            txt = string_stream.getvalue()

    except YAMLError as _exc:
        # print(f' Error yaml.dump: {_exc}')
        pass
    return txt


def read_yaml_file(fpath: str | Path, quiet: bool = False) -> dict[str, Any]:
    """
    read yaml file and return a dictionary.

    Returns empty dict if file is missing, empty, fails to parse or
    the top level is not a mapping. Parse errors are reported unless quiet.
    """
    this_dict: dict[str, Any] = {}
    path = Path(fpath)
    data = read_path_text(path)
    if not data:
        return this_dict

    try:
        yaml = YAML(typ='safe', pure=True)
        loaded = yaml.load(data)
    except YAMLError as exc:
        if not quiet:
            Msg.msg2('Error', f' : YAML parse error in {path}:\n{exc}\n', fg='red')
        return this_dict

    if loaded is None:
        return this_dict

    if not isinstance(loaded, dict):
        if not quiet:
            Msg.msg2('Error', f' : {path} must contain a YAML mapping at top level\n', fg='red')
        return this_dict

    this_dict = dict(loaded)
    return this_dict


def write_yaml_file(header: str, dic: dict[str, Any], fpath: str | Path) -> bool:
    """
    write yaml file and return success/fail
    If header is provided (must be comment lines)
    then print that at the top.
    flow style defaults to block
    """
    if not dic or not fpath:
        return False

    txt: str = header
    body = dict_to_yaml_string(dic)
    if not body:
        return False
    txt += body

    error: str = write_path_text_atomic(txt, fpath)
    if error:
        return False
    return True
