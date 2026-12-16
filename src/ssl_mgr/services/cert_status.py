# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
  service level tasks
"""
# pylint: disable=invalid-name
from ssl_mgr.utils import Log
from ssl_mgr.utils import wrap_text_lines

from ._service_data import ServiceData


def cert_status(svc: ServiceData) -> bool:
    """
    Display cert status
    Add info about production cert? Has to be at app level not here
    """
    logs = Log.logs

    space = 8 * ' '

    for lname in ['curr', 'next']:
        db_name = svc.db.db_names[lname]
        if db_name and svc.cert.get(db_name):
            info = svc.cert[db_name].cert_info()

            if not info:
                logs(f'{space} {lname:<12s} : Failed to read cert\n', fg='magenta3')
                continue

            expiry_date_str = info.expiry_date_str
            expiry_string = info.expiry_string

            expire_info = f'expires: {expiry_date_str} ({expiry_string})'
            logs(f'{space} {lname:<12s}', fg='magenta3')
            logs(f' : {expire_info}\n')

            issue_info = f'issued : {info.issue_date_str} ({info.issue_string})'
            logs(f'{space} {'':<12s} : {issue_info}\n')

            issuer_info = f'CN={info.issuer_CN} O={info.issuer_O}'
            logs(f'{space} {"issuer":>12s}', fg='tan')
            logs(f' : {issuer_info}\n')

            logs(f'{space} {"subject":>12s}', fg='tan')
            if info.subject_CN:
                logs(f' : CN={info.subject_CN}\n')
            else:
                # newer certs (e.g. letsencrypt short lived) may have no subject
                first_san = info.sans[0] if info.sans else ''
                logs(f' : (none) SAN={first_san}\n')

            logs(f'{space} {"pubkey":>12s}', fg='tan')
            logs(f' : {info.pubkey_info}\n')

            if svc.opts.verb:
                sans_formatted: str = wrap_text_lines(info.sans, 80, 24 * ' ')
                logs(f'{space} {"sans":>12s}', fg='tan')
                logs(f' : {sans_formatted}\n')
                logs(f'{space} {"sig_algo":>12s}', fg='tan')
                logs(f' : {info.sig_algo}\n')
    return True
