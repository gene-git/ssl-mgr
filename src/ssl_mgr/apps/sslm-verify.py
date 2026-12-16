#!/usr/bin/python
# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Managerment Tools
- Take directory on command line in which cert.pem and chain.pem reside
"""
# pylint: disable=invalid-name
import sys
from pathlib import Path

from ssl_mgr.utils import Msg
from ssl_mgr.crypto_cert import (cert_verify_file)
from ssl_mgr.crypto_base import (CertInfo, cert_info_from_pem_string)
from ssl_mgr.utils import read_pem


def _help():
    """
    usage
    """
    me = Path(sys.argv[0]).name
    Msg.msg(f'{me} [-h] <dir with cert/chain pem files>\n', fg='cyan')
    Msg.msg('  Verifies cert using public key from chain.\n')


def _options() -> tuple[str, str]:
    """
    If "-s" then summary => True
    All remaining args are passed back
    in argv (or None)
    Returns
      (cert_file: str, chain_file: str)
    """
    cert_dir: str = ''

    if len(sys.argv) > 1:
        if sys.argv[1] in ('-h', '--help'):
            _help()
            sys.exit()

        cert_dir = sys.argv[1]
        cert_dir_path = Path(cert_dir)
        if not cert_dir_path.is_dir():
            if cert_dir_path.is_file():
                cert_dir_path = cert_dir_path.parent
    else:
        _help()
        sys.exit()

    cert_file = ''
    chain_file = ''
    if cert_dir:
        cert_file_path = cert_dir_path / 'cert.pem'
        chain_file_path = cert_dir_path / 'chain.pem'

        if cert_file_path.is_file() and chain_file_path.is_file():
            cert_file = str(cert_file_path)
            chain_file = str(chain_file_path)
        else:
            cert_file = ''
            chain_file = ''

    if not (cert_file and chain_file):
        Msg.msg(f'Failed to find cert.pem, chain.pem given {cert_dir}\n', fg='red')
        sys.exit()

    return (cert_file, chain_file)


def _print_cert_infos(cert_infos: list[CertInfo]):
    """
    Print List of cert info
    """
    for info in cert_infos:
        info.print()
        Msg.msg('\n')


def read_pem_string(fpath: str | Path) -> str:
    """
    read in as string
    """
    path = Path(fpath)
    cert_dir_path = path.parent
    cert_filename = path.name

    cert_bytes = read_pem(cert_dir_path, cert_filename)
    cert_string = cert_bytes.decode()
    return cert_string


def main():
    """
    Certificate manager
    """
    Msg.initialize()
    (cert_file, chain_file) = _options()
    (verified, msg) = cert_verify_file(cert_file, chain_file)

    dashes = 70 * '-' + '\n'
    Msg.msg(f'{dashes}', fg='green3')
    if verified:
        Msg.msg('Certificate ** Verified **\n', fg='green3')
        Msg.msg(f'{dashes}', fg='green3')
    else:
        Msg.msg('Certificate ** Failed **\n', fg='red')
        Msg.msg(f'{dashes}', fg='green3')
        Msg.msg(msg + '\n')

    #
    # Info on cert
    #
    Msg.msg('Certificate Info:\n\n', fg='tan')
    pem = read_pem_string(cert_file)
    cert_infos = cert_info_from_pem_string(pem)
    _print_cert_infos(cert_infos)

    Msg.msg('Chain Info:\n\n', fg='tan')

    pem = read_pem_string(chain_file)
    cert_infos = cert_info_from_pem_string(pem)
    _print_cert_infos(cert_infos)
    Msg.write_html()


# -----------------------------------------------------
if __name__ == '__main__':
    main()
