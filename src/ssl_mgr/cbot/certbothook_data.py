# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
load certbot config
"""
# pylint: disable=invalid-name, too-many-instance-attributes
# pylint: disable=too-few-public-methods
import os
from pathlib import Path

from ssl_mgr.db import SslDb
from ssl_mgr.utils import get_my_hostname
from ssl_mgr.utils import (Log, LogZone)
from ssl_mgr.utils import set_restrictive_file_perms
from ssl_mgr.utils import make_dir_path
from ssl_mgr.config import SslOpts


def _log_keep(value) -> int:
    """ config value -> number of certbot log backups to keep (>= 1) """
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        return 20


class CertbotHookData:
    """
    Base class with data (no methods)
    Used by certbot hook. CertbotHook is passed in and called via certbot
    external executable (as a "hook").
    This uses less info/data than Certbot which
    is called from from sslm-mgr itself.
    """
    # pylint: disable=too-many-arguments,too-many-positional-arguments
    def __init__(self,
                 lname: str,
                 grp_name: str,
                 svc_name: str,
                 opts: SslOpts,  # | None = None,
                 debug: bool = False):

        self.lname: str = lname                  # curr or next
        self.db_name: str = ''
        self.apex_domain: str = grp_name
        self.svc_name: str = svc_name
        self.opts: SslOpts = opts

        self.challenge_proto: str = ''         # http or dns

        self.debug: bool = debug

        self.this_host: str = ''
        self.uid: int = os.geteuid()

        #
        # called_from_certbot via cerbot ->sslm-auth-hook
        # old was cmdline = false means called from certbot
        #
        called_from_certbot: bool = opts.called_from_certbot

        if not Log.is_initialized():
            # running as hook program
            Log.initialize(self.opts.logdir, zone=LogZone.CERTBOT, rollover=False)
            Log.logs('auth_hook: init logging\n')

        #
        # certbot logdir (--logs-dir) (default /var/log/letsencrypt)
        #
        logdir_lets_path = Path(self.opts.logdir) / 'letsencrypt'
        if not make_dir_path(logdir_lets_path):
            logdir_lets_path = Path('/tmp') / 'letsencrypt'
            make_dir_path(logdir_lets_path)
        self.logdir_letsencrypt = str(logdir_lets_path)

        set_restrictive_file_perms(self.logdir_letsencrypt)
        self.certbot_log_keep: int = _log_keep(self.opts.certbot_log_keep)

        Log.log(f'Cerbothook: {grp_name} {svc_name}\n')

        self.db = SslDb(self.opts.top_dir, grp_name, svc_name)
        self.cb_dir = self.db.cb_dir
        self.db_name = self.db.db_names[lname]

        #
        # certbot work dir (--work-dir)(default is /var/lib/letsencrypt)
        #
        workdir_path: Path = Path(self.cb_dir) / 'work'
        set_restrictive_file_perms(workdir_path)
        self.workdir_letsencrypt = str(workdir_path)

        (self.this_host, self.this_fqdn) = get_my_hostname()

        self.env = self.Env()
        if called_from_certbot:
            # no point unless certbot manual auth hook
            self.env.refresh()

    class Env:
        """ certbot hooks get env variables """
        def __init__(self):
            #
            # for auth and cleanup
            #
            self.domain: str = ''
            self.validation: str = ''
            self.token: str = ''
            self.remaining_challenges: int = 0
            self.all_domains: list[str] = []

            #
            # for cleanup
            #
            self.auth_output: str = ''

        def refresh(self):
            """
            Fetch certbot env variables
            """
            # for auth and cleanup
            self.domain = ''
            domain = os.getenv('CERTBOT_DOMAIN')
            if domain:
                self.domain = domain

            self.validation = ''
            validation = os.getenv('CERTBOT_VALIDATION')
            if validation:
                self.validation = validation

            self.token = ''
            token = os.getenv('CERTBOT_TOKEN')
            if token:
                self.token = token

            remaining_challenges = os.getenv('CERTBOT_REMAINING_CHALLENGES')
            if remaining_challenges:
                self.remaining_challenges = int(remaining_challenges)
            else:
                self.remaining_challenges = 0

            all_domains = os.getenv('CERTBOT_ALL_DOMAINS')
            if all_domains:
                self.all_domains = all_domains.split(',')
            else:
                self.all_domains = []

            # for cleanup
            auth_output = os.getenv('CERTBOT_AUTH_OUTPUT')
            if not auth_output:
                auth_output = ''

            # logger.log(f'cerbothook Env: domain={self.domain}')

    def certbot_log_opts(self) -> list[str]:
        """
        certbot options for its log file:
         - our log dir
         - limit rotated logs kept (certbot default is 1000)
        """
        return ['--logs-dir', self.logdir_letsencrypt,
                '--max-log-backups', str(self.certbot_log_keep)]

    def prune_certbot_logs(self):
        """
        Remove certbot logs beyond certbot_log_keep.

        certbot only removes the one log at its limit, so logs left over
        from runs with a larger limit (e.g. the default 1000) would
        otherwise stay forever.
        """
        prune_certbot_logs(self.logdir_letsencrypt, self.certbot_log_keep)


def prune_certbot_logs(logdir: str, keep: int) -> int:
    """
    Remove letsencrypt.log.<N> for N > keep in logdir.
    Returns number of files removed.
    """
    removed = 0
    try:
        files = list(Path(logdir).glob('letsencrypt.log.*'))
    except OSError:
        return removed

    for path in files:
        suffix = path.name.rsplit('.', 1)[-1]
        if not suffix.isdigit() or int(suffix) <= keep:
            continue
        try:
            path.unlink()
            removed += 1
        except OSError as exc:
            Log.log(f'Warning: failed to remove old certbot log {path}: {exc}\n')

    if removed:
        Log.log(f'Removed {removed} old certbot log(s) from {logdir}\n')
    return removed
