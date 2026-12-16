# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Auth push
"""
from ssl_mgr.utils import Log

from .auth_push_dns import auth_push_dns
from .auth_push_http import auth_push_http
from .certbothook_data import CertbotHookData


def auth_push(certbot: CertbotHookData, auth_data_rows: list[str]) -> bool:
    """
    Push acme validation
    Input : list of validations strings
    Push back to certbot for validation via:
    http or dns
    Returns True if all okay
    """
    log = Log.log
    log(f'auth_push acme: {certbot.challenge_proto}\n', adash=True)
    if certbot.challenge_proto == 'http':
        return auth_push_http(certbot, auth_data_rows)
    return auth_push_dns(certbot, auth_data_rows)
