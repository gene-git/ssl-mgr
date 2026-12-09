# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Print cert info
"""
# from collections.abc import (Callable)

from ssl_mgr.utils import Msg
from .certinfo_data import CertInfoData


def _sans_format(sans: list[str], max_width: int, leader: str) -> str:
    """
    Break up long sans into multiple lines
    All but first line have leader in front
    """
    if not sans:
        return ''

    san_fmt = ''
    this_width = 0
    for item in sans:
        this_width += len(item)
        if this_width > max_width:
            san_fmt += '\n' + leader + item + ', '
            this_width = 0
        else:
            san_fmt += item + ', '

    return san_fmt


# def certinfo_print(info: CertInfoData, log: Callable[..., None] = print):
def certinfo_print(info: CertInfoData):
    """
    display content of certinfo
    """
    if not info:
        return

    if info.expiry_date_str:
        Msg.msg('Expires  : ', fg='tan')
        Msg.msg(f'{info.expiry_date_str} ({info.expiry_string})\n')

    if info.issue_date_str:
        Msg.msg('Issued   : ', fg='tan')
        Msg.msg(f'{info.issue_date_str} ({info.issue_string})\n')

    if info.issuer_rfc4514:
        Msg.msg('Issuer   : ', fg='tan')
        Msg.msg(f'Issuer   : {info.issuer_rfc4514}\n')

    if info.subject_rfc4514:
        Msg.msg('Subject  : ', fg='tan')
        Msg.msg(f'{info.subject_rfc4514}\n')

    if info.sans:
        leader = 11 * ' '
        san_fmt = _sans_format(info.sans, 60, leader)
        Msg.msg('Sans     : ', fg='tan')
        Msg.msg(f'{san_fmt}\n')

    if info.pubkey_info:
        Msg.msg('Pubkey   : ', fg='tan')
        Msg.msg(f'{info.pubkey_info}\n')

    if info.sig_algo:
        Msg.msg('Sig algo : ', fg='tan')
        Msg.msg(f'{info.sig_algo}\n')

    # if info.sig_hash:
    #     print(f'Sig hash : {info.sig_hash}')

    if info.key_algo_str:
        Msg.msg('Key algo : ', fg='tan')
        Msg.msg(f'{info.key_algo_str}\n')
