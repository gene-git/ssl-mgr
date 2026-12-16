# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
TLSA data communiation class
"""
# pylint: disable=too-few-public-methods, too-many-instance-attributes
# pylint: disable=too-few-public-methods
from ssl_mgr.utils import Log


class DaneTls:
    """
    Data for one dane tls item
    """
    def __init__(self):
        self.port: int = -1
        self.proto: str = ''
        self.usage: int = -1
        self.selector: int = -1
        self.match_type: int = -1
        self.subtype: str = ''

    def from_list(self, items: list[str | int]) -> bool:
        """
        Map config list format to our data.

        Older config file has each item as a list :
           [port, proto, usage, selector, match_type, subtype]
        and subtype is optional
        """
        if not items:
            return True

        if len(items) < 5:
            Log.logs('Error: dane tls must have 5 or 6 elements\n')
            Log.logs(f'  : {items}\n')
            return False

        self.port = int(items[0])
        self.proto = str(items[1])
        self.usage = int(items[2])
        self.selector = int(items[3])
        self.match_type = int(items[4])
        if len(items) > 5:
            self.subtype = str(items[5])

        return True

    def from_dict(self, items: dict[str, str | int]) -> bool:
        """
        Map config list format to our data.

        Config file has each item as a dictionary:
        with keys: (port: , proto, usage, selector, match_type, subtype)
        and subtype is optional
        """
        if not items:
            return True

        keys = ('port', 'proto', 'usage', 'selector', 'match_type', 'subtype')

        value: int | str | None = ''
        num_values: int = 0
        for key in keys:
            value = items.get(key)
            if value is not None:
                setattr(self, key, value)
                num_values += 1

        if num_values < 5:
            Log.logs('Warnning', fg='yellow')
            Log.logs(f' : dane_tls has {num_values} elemnts, but should be >= 5\n')

        return True
