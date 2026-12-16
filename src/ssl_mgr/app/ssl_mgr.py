# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
  ssl-mgr application Class
   - Application works on one or more group-service pairs.
   - Doing multiples, allows a single DNS update which is more efficient.
"""
# pylint: disable=too-many-instance-attributes
# pylint: disable=too-few-public-methods

from ssl_mgr.utils import Log

from .ssl_mgr_data import SslMgrData
from .clean import cleanup
from .certs_to_prod import certs_to_production
from .server_restarts import server_restarts
from .check_production_synced import check_production_synced


class SslMgr(SslMgrData):
    """
    SSL manager class
    """
    def do_tasks(self) -> bool:
        """
        Run whatever been tasked to do
        """
        try:
            if not self.okay:
                return False
            _check_production_synced(self)
            return _execute_tasks(self)
        finally:
            if self.lock_acquired:
                self.lockmgr.release()
                self.lock_acquired = False


def _is_status_only(mgr: SslMgr) -> bool:
    """
    True if this run only reports status (no task can change certs/prod).
    """
    opts = mgr.opts
    change_opts = ('renew', 'roll', 'new_keys', 'new_csr', 'new_cert', 'copy_csr',
                   'next_to_curr', 'certs_to_prod', 'force_server_restarts', 'dns_refresh')
    return not any(getattr(opts, opt, False) for opt in change_opts)


def _check_production_synced(mgr: SslMgr) -> bool:
    """
    Check production is up to date.
    Can get out of date when there are problems
    like failing to restart server after renew.

    If out of sync: copy to production and restart servers -
    except for status only runs, which never change anything.
    Returns True if in sync.
    """
    logs = Log.logs

    in_sync = check_production_synced(mgr)
    if in_sync:
        return True

    if _is_status_only(mgr):
        logs(' Warning: production out of sync - run "sslm-mgr -renew" or '
             '"sslm-mgr dev --certs-to-prod --force-server-restarts"\n', fg='gold1')
        return False

    logs(' Production resync needed - will update & restart servers\n')
    mgr.opts.certs_to_prod = True
    mgr.opts.force_server_restarts = True
    return False


def _execute_tasks(ssl_mgr: SslMgr) -> bool:
    """
    execute all required tasks.

    If any errors occur along the way => exit.

    Run whatever have been tasked to do
    Group level tasks delegated down to group
    It in turn delegates service level tasks
    - Tasks: status, renew, roll
    - dev options/tasks also supported.
    """
    logs = Log.logs
    logsv = Log.logsv

    #
    # Each group executes its tasks
    #
    logs('Start group/domain tasks :\n', adash=True, fg='dark_goldenrod')
    for (grp_name, group) in ssl_mgr.groups.items():
        if not group.do_tasks():
            logs(f' Errors with {grp_name}\n')
            ssl_mgr.okay = False
            return False

        # keep any changes
        ssl_mgr.changes.add_group_change(grp_name, group.change)

    logs('\n✔ Done group tasks:\n', fg='dark_goldenrod')

    #
    # Tasks for app level:
    # Order is important
    #   certs changed:
    #     - copy cert/key files to production
    #       can be curr + next, or curr (can be next but need curr)
    #     - push cert/keys to all servers (web and all email servers)
    #     - if new curr (roll)
    #       - restart all email servers (internal + border)
    #         so they get the new curr keys/certs
    #   - If dns changed (tlsa records)
    #       - resign zones push to primary
    #
    # - Copy (all) certs to prod if any changed
    #   We assume nothing has messed up the unchanged ones
    # Should we change to only copy changed ones?
    #

    if not certs_to_production(ssl_mgr):
        ssl_mgr.okay = False
        return False

    if not server_restarts(ssl_mgr):
        logs('Error: server_restarts failed\n')
        ssl_mgr.okay = False
        return False

    #
    # Cleanup
    #
    logsv('Cleanup and release lock\n', fg='dark_goldenrod')
    cleanup(ssl_mgr)

    return ssl_mgr.okay
