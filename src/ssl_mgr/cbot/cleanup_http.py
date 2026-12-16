# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
certbot cleanup hook
 - http push to web server
 - dns - accumulate till have domains for this cert
"""
import shlex

from pyconcurrent import run_prog

from ssl_mgr.utils import read_path_text
from ssl_mgr.utils import write_path_text
from ssl_mgr.utils import Log

from .auth_push_http import acme_http_token_path
from .certbothook_data import CertbotHookData
from .unlink_file import cbot_unlink_file


def _remove_web_server_token(certbot: CertbotHookData, token_path: str):
    """
    Remove 1 token from every web server.
     - local: unlink
     - remote: ssh rm
    """
    if not (certbot.opts.web and certbot.opts.web.servers):
        return

    if certbot.debug:
        Log.logs(f'  debug: skip removing web token {token_path}\n')
        return

    for web_serv in certbot.opts.web.servers:
        if web_serv in (certbot.this_host, certbot.this_fqdn):
            cbot_unlink_file(token_path)
        else:
            rm_cmd = f'/usr/bin/rm -f {shlex.quote(token_path)}'
            pargs = ['/usr/bin/ssh', web_serv, rm_cmd]
            (ret, _out, err) = run_prog(pargs, verb=True)
            if ret != 0:
                Log.logs(f'  Warning: failed to remove {token_path} on {web_serv}: {err}\n')


def cleanup_hook_http(certbot: CertbotHookData):
    """
    clean http-01
       - remove the acme challenge token fils from web server(s)
    """
    # domain = certbot.env.domain
    cb_dir = certbot.db.cb_dir
    web_token_path = acme_http_token_path(cb_dir)

    #
    # List of tokens to be removed from web server(s)
    #
    data: str | None = read_path_text(web_token_path)
    if not data:
        return

    web_token_data: list[str] = data.splitlines()

    for token_path in web_token_data:
        _remove_web_server_token(certbot, token_path)

    #
    # Write empty web_token_path so it is ready
    # for next bunch to be appended
    #
    _error: str = write_path_text('', web_token_path)
