# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Worked functions
"""
import os
import stat
from pathlib import Path
from pwd import getpwnam
from grp import getgrnam
import tempfile

from pyconcurrent import run_prog

# from ssl_mgr.utils import make_dir_path
from ssl_mgr.utils import write_path_text_atomic
from ssl_mgr.utils import Log

from .certbothook_data import CertbotHookData
from .unlink_file import cbot_unlink_file


def _fix_file_permission(certbot: CertbotHookData, token_path: str):
    """
    Token must be readable by webserver
     - we assume uid/gid for user 'http' is same on this machine as on
       web server
    """
    logs = Log.logs

    user_http = 'http'
    http_uid = getpwnam(user_http).pw_uid
    http_gid = getgrnam(user_http).gr_gid

    file_mode = stat.S_IRUSR | stat.S_IWUSR
    file_mode |= stat.S_IRGRP | stat.S_IROTH
    try:
        os.chmod(token_path, file_mode)
    except OSError as err:
        logs(f'  Failed to chmod {token_path} : {err}\n')

    if certbot.uid == 0:
        try:
            os.chown(token_path, http_uid, http_gid)
        except OSError as err:
            txt = f'{http_uid}:{http_gid}: {err}'
            logs(f'  Failed to chown {token_path} to {txt}\n')
    else:
        logs('  http push needs root to change file owner/group\n')


def _token_to_webservers(certbot: CertbotHookData, token_path: str, validation: str):
    """
    Copy the acme validation token to one or more web servers
     - <server_dir>/<apex_domain>/.well-known/acme-challenge/<token>
     - local web server: write file directly
     - remote web server: use scp
       (make sure scp works without a passphrase prompt)
    Make sure web server can read file.
    Remote web server(s) must use same uid/gid for user http as this machine.
    """
    logs = Log.logs

    val_data = validation + '\n'
    temp_token_name: str = ''
    for web_server in certbot.opts.web.servers:
        if web_server in (certbot.this_host, certbot.this_fqdn):
            #
            # Local web server - write file
            #
            err: str = write_path_text_atomic(val_data, token_path)
            if err:
                logs(f'  Error writing token {token_path}: {err}\n')
                continue
            _fix_file_permission(certbot, token_path)

        else:
            #
            # Remote web server - write temp file once and scp it
            #
            if not temp_token_name:
                with tempfile.NamedTemporaryFile(mode='w', prefix='cb-', delete=False) as temp_token:
                    temp_token.write(val_data)
                    temp_token_name = temp_token.name
                _fix_file_permission(certbot, temp_token_name)

            dst = f'{web_server}:{token_path}'
            pargs = ['/usr/bin/scp', '-p', temp_token_name, dst]
            (ret, _sout, serr) = run_prog(pargs, verb=True)
            if ret != 0:
                logs(f'  Error copying token to {dst}: {serr}\n')

    if temp_token_name:
        cbot_unlink_file(temp_token_name)


def acme_http_token_path(cb_dir: str) -> str:
    """
    File used to save list of all the acme
    validation tokens.
    Cleanup uses this to remove each challengre file from web server
    """
    web_token_path = Path(cb_dir) / 'web-tokens'
    return str(web_token_path)


def _save_web_tokens(cb_dir: str, web_token_data: str):
    """
    Save token paths for clean_hook to remove
    We assume we get all domains for this cert
    so can use 'w' instead of 'a'
    """
    logs = Log.logs

    web_token_path = acme_http_token_path(cb_dir)
    error: str = write_path_text_atomic(web_token_data, web_token_path)
    if error:
        logs(f'Failed to save web tokens to {web_token_path}: {error}\n')


def auth_push_http(certbot: CertbotHookData, auth_data_rows: list[str]) -> bool:
    """
    Push each validation string to the token file on web server
    each row is: domain validation token
    """
    # pylint: disable=too-many-locals
    log = Log.log
    logs = Log.logs

    logs('    auth_push_http\n')

    apex_domain: str = certbot.apex_domain
    acme: str = '.well-known/acme-challenge'
    web_token_data: str = ''

    for row in auth_data_rows:
        if not row or row.startswith('#') or row.startswith(';'):
            continue

        parts = row.split()
        if len(parts) != 3:
            continue
        (domain, validation, token) = parts
        log(f'  {domain} {validation} {token}\n')

        #
        # x.apex_domain has its web data served from .../apex_domain/...
        #   e.g. /srv/https/Sites/<apex_domain>/.well-known/acme-challenge
        # So we dont actually use 'domain'
        #
        token_path = Path(certbot.opts.web.server_dir) / apex_domain / acme / token

        #
        # Keep list of token paths so they can be removed in clean up
        #
        web_token_data += str(token_path) + '\n'

        log(f'  {token_path}\n')
        if certbot.debug:
            test_token_path = Path(certbot.db.cb_dir) / 'tokens' / token

            logs(f'Deb skip: push webserver : {domain} -> {token_path}\n')
            logs(f'    copy: {test_token_path}\n')
            val_data = validation + '\n'

            err: str = write_path_text_atomic(val_data, test_token_path)
            if err:
                logs(err)
            continue

        # copy to web server(s)
        _token_to_webservers(certbot, str(token_path), validation)

    #
    # Save token paths for clean_hook to remove
    # We assume we get all domains for this cert
    # so can use 'w' instead of 'a'
    #
    logs('  saving web-tokens\n')
    cb_dir = certbot.db.cb_dir
    _save_web_tokens(cb_dir, web_token_data)
    return True
