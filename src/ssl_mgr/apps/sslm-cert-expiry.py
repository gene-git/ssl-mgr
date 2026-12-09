#!/usr/bin/python
# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Managerment Tools
 - Read cert pem file
 - show if certificate is expiring
"""
# pylint: disable=invalid-name
import sys
from ssl_mgr.utils import Msg
from ssl_mgr.crypto_base import (read_cert, cert_time_to_expire)


def _parse_args() -> list[str]:
    """
    Returns list of cert filenames.
    """
    cert_files: list[str] = []
    if len(sys.argv) > 1:
        cert_files = sys.argv[1:]
    return cert_files


def main():
    """
    Cert expiration check.
    1 arg - cert file.
    """
    Msg.initialize()
    cert_files = _parse_args()
    if not cert_files:
        Msg.msg('Missing cert_file arg\n')
        return

    max_days = 30
    for file in cert_files:
        cert = read_cert(file)
        if not cert:
            Msg.msg(f'Not a cert : {file}\n')
            continue

        (date_str, days_left) = cert_time_to_expire(cert)
        renew = 'no'
        if days_left < max_days:
            renew = 'yes'
        Msg.msg(f'{file}', fg='tan')
        Msg.msg(f' : Expires={date_str} ({days_left} days) -> Renew={renew}\n')
    Msg.write_html()


if __name__ == '__main__':
    main()
