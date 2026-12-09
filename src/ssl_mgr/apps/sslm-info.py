#!/usr/bin/python
# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Managerment Tools
- Display Info about keys and certs (in pem format)
- Default mode uses internal code
- With "-v" invokes "openssl" to give independent view.
"""
# pylint: disable=invalid-name
import sys
from pathlib import Path

from pyconcurrent import run_prog

from ssl_mgr.utils import Msg
from ssl_mgr.utils import open_file
from ssl_mgr.crypto_base import (csr_pem_info, cert_pem_info, key_pem_info)
from ssl_mgr.crypto_base import cert_split_pem_string


def _help():
    """
    usage
    """
    me = Path(sys.argv[0]).name
    Msg.msg(f'{me} [-v] [-h] <pem file(s)>\n', fg='cyan')
    Msg.msg('  Display info aboujt cert, key, chain or csr file(s) in pem format\n')
    Msg.msg('  Pem files read from stdin if not specified\n')
    Msg.msg('  By default uses internal code to display summary\n')
    Msg.msg('  -v :  provide additional verbose details using openssl\n')


def _options() -> tuple[bool, list[str]]:
    """
    If "-s" then summary => True
    All remaining args are passed back
    in argv (or None)
    Returns
        tuple(summary: bool, argv: list[str])
    """
    summary = True
    argv: list[str] = []
    if len(sys.argv) > 1:
        if sys.argv[1] in ('-h', '--help'):
            _help()
            sys.exit()

        argv = sys.argv[1:]
        if sys.argv[1] in ('-v', '--verb', '--verbose'):
            summary = False
            if len(sys.argv) > 2:
                argv = sys.argv[2:]

    return (summary, argv)


def _read_cert(argv: list[str]) -> dict[str, str]:
    """
    Read into buffer
    """
    data: dict[str, str] = {}
    if argv:
        for file in argv:
            fobj = open_file(file, 'r')
            if fobj:
                buf = fobj.read()
                data[file] = buf
                fobj.close()
            else:
                Msg.msg(f'Error reading {file}\n', fg='red')
    else:
        fobj = sys.stdin
        buf = fobj.read()
        data['stdin'] = buf

    return data


def _show_one(label: str, pem_string: str):
    """
    Print content of one item
    Can handle:
      Certificate       : 'cert'
      Key (EC or RSA)   : 'key'
      CSR               : 'req'
    """
    if 'KEY' in label:
        ssl_cmd = 'ec'

    elif 'REQUEST' in label:
        ssl_cmd = 'req'
    else:
        ssl_cmd = 'x509'

    pargs = ['/usr/bin/openssl', ssl_cmd, '-text', '-noout']
    (retc, out, err) = run_prog(pargs, input_str=pem_string)
    if retc != 0:
        Msg.msg(f'Error : {retc}\n', fg='red')
        Msg.msg(err + '\n')
    elif out:
        Msg.msg(out + '\n')


def _show_summary(label: str, pem_string: str):
    """
    Use internal library to parse the certificate
    """
    pem_bytes = pem_string.encode()
    if 'KEY' in label:
        info = key_pem_info(pem_bytes)
        info.print()

    elif 'REQUEST' in label:
        info = csr_pem_info(pem_bytes)
        info.print()

    else:
        info = cert_pem_info(pem_bytes)
        info.print()


def _process_all(summary: bool, data: dict[str, str]):
    """
    Process each item in data.
      Each item may need to be split into individuaal parts
    """
    if not data:
        return

    dash_long = 70 * '-' + '\n'
    dash_short = 35 * '-' + '\n'
    for (file, buf) in data.items():
        Msg.msg(dash_long, fg='green')
        Msg.msg(file + '\n', fg='tan')
        Msg.msg(dash_short, fg='green')

        pem_items = cert_split_pem_string(buf)

        if not pem_items:
            continue

        for (label, cert_pem) in pem_items:
            Msg.msg('\n')
            if summary:
                _show_summary(label, cert_pem)
            else:
                _show_one(label, cert_pem)


def main():
    """
    Certificate manager
    """
    Msg.initialize()
    (summary, argv) = _options()
    data = _read_cert(argv)
    _process_all(summary, data)
    Msg.write_html()


if __name__ == '__main__':
    main()
