# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
# pylint: disable=too-many-locals
"""
certbot auth hook
 - cerbot runs standaline program
   sslm_auth_hook='/usr/lib/ssl-mgr/sslm-auth-hook
 - this supports that executable
 - http push to web server
 - dns has file with acme-challenges copied to dns zone include area
   then zone(s) are signed and pushed to dns-primary server
 - certbot calls this hook for each domain in cert.
   We accumulate till have all domains for this cert.
   certbot sets env variables
   e.g. telling us when last (sub) domain is passed in which we then
   use to trigger sending all acme-challenges out
   (to web or dns server as appropriate)
"""
from pathlib import Path

from ssl_mgr.utils import append_path_text
from ssl_mgr.utils import read_path_text
from ssl_mgr.utils import rename_backup
from ssl_mgr.utils import Log

from .certbothook_data import CertbotHookData
from .auth_push import auth_push


def auth_data_reset(cb_dir: str | Path):
    """
    Remove any stale auth-data left by an interrupted run.
    Called before certbot is invoked.
    """
    auth_data_path = Path(cb_dir) / 'auth-data'
    auth_data_path.unlink(missing_ok=True)


def auth_hook(certbot: CertbotHookData) -> bool:
    """
    Auth hook handler
    Returns False on error (hook program then exits non-zero).
    """
    log = Log.log

    result = True
    certbot.env.refresh()
    domain = certbot.env.domain
    validation = certbot.env.validation
    token = certbot.env.token
    remaining_challenges = certbot.env.remaining_challenges
    #
    # Update log file
    #
    log(f'auth_hook: domain = {domain}\n')
    log(f'auth_hook: validation = {validation}\n')
    log(f'auth_hook: token = {token}\n')
    log(f'auth_hook: remaining_challenges = {remaining_challenges}\n')

    #
    # token being set is a good way to determine http vs dns
    # As certbot only sends token for http
    # Should match ssl_ca.info.ca_validation (our request to certbot)
    #
    if token:
        certbot.challenge_proto = 'http'
    else:
        certbot.challenge_proto = 'dns'

    log(f'auth_hook: challenge_proto = {certbot.challenge_proto}\n')

    #
    # Keep all data in file until all domains have been processed
    #  - We pass down group-service to hook - use to keep
    #    our data has domain as apex dir
    #
    # cb_dir = certbot.db.cb_dir
    # auth_data_file = 'auth-data'

    cb_dir_path = Path(certbot.db.cb_dir)
    auth_data_path = cb_dir_path / 'auth-data'

    if token:
        # http challenge
        data = f'{domain} {validation} {token}\n'
    else:
        # dns challenge
        data = f'{domain} {validation}\n'

    #
    # Save (or append) this (sub)domain challenge into auth_data
    #
    if not auth_data_path.exists():
        #
        # First call for this cert => create new auth_data file with header
        #
        header: str = ''
        header = f'# {domain} {certbot.challenge_proto}\n'
        header += f'# Domains = {certbot.env.all_domains}\n'
        data = header + data

    error: str | None = append_path_text(data, auth_data_path)
    if error:
        log(error)
        error = f'auth_hook: Fatal error writing {auth_data_path}'
        log(error)
        raise OSError(error)

    #
    # When all (sub)domains done => push them out
    #
    if remaining_challenges == 0:
        log('auth_hook: last challenge => auth_push\n')

        #
        # Read back all the challenges
        #
        auth_data = read_path_text(auth_data_path)

        #
        # rename auth_data file so is not reused
        # (another option is to remove auth_data_path.unlink())
        #
        rename_backup(auth_data_path, ".prev")

        #
        # Push all challenges out
        #
        if auth_data:
            auth_data_rows = auth_data.splitlines()
            result = auth_push(certbot, auth_data_rows)
        else:
            log(f'empty auth data - not possible! {auth_data_path}\n')
            result = False

    return result
