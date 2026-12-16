# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
# pylint: disable=too-many-locals
"""
Restart servers after cert update
"""
import shlex

from pyconcurrent import run_prog

from ssl_mgr.utils import Log
from ssl_mgr.dns_base import dns_restart
from ssl_mgr.config import (ConfServ, ConfDns, ConfSvcDep)
from ssl_mgr.groups import (GroupChange, GroupChanges)
from ssl_mgr.groups import (tlsa_copy_to_dns_serv, tlsa_dns_out_of_date)

from .ssl_mgr_data import SslMgrData


def _check_svc_deps(group_change: GroupChange | None, svc_names: list[str]) -> list[str]:
    """
    Return list of changed services that are in svc_names (empty if none).
    """
    if not (group_change and group_change.svc_names):
        return []
    return [svc for svc in group_change.svc_names if svc in svc_names]


def check_depends(changes: GroupChanges, server: ConfDns | ConfServ) -> bool:
    """
    Check if any service listed in svc_depends changed,
    or any of the generic 'depends' (cert, tlsa, dns) changed.

    svc_depends: Only in ConfServ not ConfDns
    """
    logs = Log.logs

    found_change = False
    svc_depends: list[ConfSvcDep] = getattr(server, 'svc_depends', [])
    for svc_dep in svc_depends or []:
        domain = svc_dep.domain
        services = svc_dep.services

        if domain.lower() in ('*', 'all', 'any'):
            # match any domain
            for (group_name, group_change) in changes.group.items():
                got_svc = _check_svc_deps(group_change, services)
                if got_svc:
                    found_change = True
                    logs(f' Changed svc_dep: {domain} => {group_name} {got_svc}\n')
        else:
            # match specific domain
            got_svc = _check_svc_deps(changes.group.get(domain), services)
            if got_svc:
                found_change = True
                logs(f' Changed svc_dep: {domain} => {got_svc}\n')

    if found_change:
        return True

    if server.depends and changes.any.depends:
        found = set(server.depends).intersection(changes.any.depends)
        if found:
            logs(f' depends triggered {found}\n')
            return True
    return False


def _check_restart_needed(ssl_mgr: SslMgrData, server: ConfDns | ConfServ) -> bool:
    """
    Check if restart needed
    Return True if needed, otherwise False
    """
    logs = Log.logs

    if not server or not server.restart_cmd:
        return False

    if ssl_mgr.opts.force_server_restarts:
        return True

    #
    # Check depends and svc_depends
    #
    changes = ssl_mgr.changes
    has_dep_changes = check_depends(changes, server)
    if not has_dep_changes:
        return False

    #
    # restart needed - Check we have privs to do this
    #
    if not ssl_mgr.opts.root_privs:
        logs(f'{"":>11s}Warning', fg='gold1')
        logs(' root privs needed to restart server\n')
        if ssl_mgr.opts.debug:
            return True
        return False
    return True


def _do_one_restart(ssl_mgr: SslMgrData, cmds: list[str], host: str | None = None) -> int:
    """
    Runs command in cmds (or each command if a list)
        - cmds can be single command or list of commands
    return:
        - the number of fails.
    For a list of commands each failing command adds to the count
    """
    logs = Log.logs

    num_fails = 0
    for restart_cmd in cmds:
        if not restart_cmd:
            continue
        this_cmd = shlex.split(restart_cmd)

        pargs: list[str] = []
        if host:
            pargs = ['/usr/bin/ssh', host]

        pargs += this_cmd
        if ssl_mgr.opts.debug:
            logs('\n')
            logs(f'  debug: {pargs}\n')
        else:
            test = ssl_mgr.opts.debug
            (retc, _sout, _serr) = run_prog(pargs, test=test, verb=True)
            if retc != 0:
                logs('\n')
                logs(f'Error: restarting {pargs} (see logfile)\n')
                num_fails += 1

    return num_fails


def _restart_server(ssl_mgr: SslMgrData, server: ConfServ) -> tuple[bool, int, int]:
    """
    Run restart command on host (local or remote)
    Return (num_fails, num_total)
    The restart command can be 1 item or a list of items to run.
    """
    logs = Log.logs
    log = Log.log

    restart_needed = _check_restart_needed(ssl_mgr, server)
    if not restart_needed:
        return (True, 0, 0)

    if not server.restart_cmd:
        return (True, 0, 0)

    #
    # NB if restart has more than 1 command,
    # a failure of any of themn counts as a fail.
    #
    num_fails_tot = 0
    num_restarts_tot = 0
    okay = True
    for host in server.servers:
        logs(f' {host}')
        num_restarts_tot += 1

        #
        # Use ssh if remote otherwise run cmd locally
        #
        remote = None
        if host not in (ssl_mgr.this_host, ssl_mgr.this_fqdn):
            remote = host

        num_fails = _do_one_restart(ssl_mgr, server.restart_cmd, host=remote)

        if num_fails > 0:
            okay = False
            num_fails_tot += 1
            log('\n')
            log(f'     Restart: {server.restart_cmd} had {num_fails} fails\n')

    return (okay, num_fails_tot, num_restarts_tot)


def server_restarts_non_dns(ssl_mgr: SslMgrData) -> bool:
    """
    Restart any non-DNS servers requested in ssl-mgr.conf
     If one server fails to be restarted we continue
    """
    logs = Log.logs

    okay = True
    num_fails = 0
    total = 0
    server_types = ('smtp', 'imap', 'web', 'other')
    for stype in server_types:
        server = getattr(ssl_mgr.opts, stype)
        if not server:
            continue

        logs(f'{stype:>8s} :', fg='tan')
        (isokay, fails, tots) = _restart_server(ssl_mgr, server)
        logs('\n')
        num_fails += fails
        total += tots
        if not isokay:
            okay = False
    logs('\n')

    if not okay or num_fails > 0:
        logs('   Error', fg='red')
        logs(f' : Server restarts: {num_fails} out of {total} failed\n')

    return okay


def _update_dns_tlsa(ssl_mgr: SslMgrData) -> tuple[bool, list[str]]:
    """
    Copy each group tlsa.<apex_domain> into the dns tlsa_dirs
    whenever the copy there is out of date (or --dns-refresh).

    Returns (okay, domains whose tlsa file was copied)
    """
    opts = ssl_mgr.opts
    okay = True
    copied: list[str] = []
    for (grp_name, group) in ssl_mgr.groups.items():
        if not (opts.dns_refresh or tlsa_dns_out_of_date(group)):
            continue

        if tlsa_copy_to_dns_serv(group):
            spaces = 10 * ' '
            Log.logsv(spaces)
            copied.append(grp_name)

        else:
            okay = False
    return (okay, copied)


def server_restarts_dns(ssl_mgr: SslMgrData) -> bool:
    """
    Final DNS step:
     - copy any updated TLSA files to the dns include dirs
     - sign zones and restart primary (dns.restart_cmd) if needed
    Done last so that DNS only advertises keys the servers already use.
    """
    opts = ssl_mgr.opts
    logs = Log.logs
    changes = ssl_mgr.changes
    dns_server: ConfDns = opts.dns

    logs(f'{"dns":>8s} :', fg='tan')

    (okay, tlsa_domains) = _update_dns_tlsa(ssl_mgr)
    for domain in tlsa_domains:
        if domain not in changes.dns_domains_changed:
            changes.dns_domains_changed.append(domain)
    if tlsa_domains:
        changes.any.depends.update(('tlsa', 'dns'))

    restart_needed = _check_restart_needed(ssl_mgr, dns_server)
    if opts.dns_refresh and dns_server and dns_server.restart_cmd:
        restart_needed = True

    if restart_needed:
        domains = changes.dns_domains_changed
        if opts.dns_refresh and not domains:
            domains = list(ssl_mgr.groups.keys())

        logs('  DNS restart', fg='tan')
        logs(f' : {domains}\n')

        if not dns_restart(domains, opts, debug=opts.debug):
            okay = False
            logs('   Error', fg='red')
            logs(' : DNS restart failed (see logfile)\n')
    logs('\n')
    return okay


def server_restarts(ssl_mgr: SslMgrData) -> bool:
    """
    Restart servers
    N.B.
     Order is important, first restart any non-DNS servers (mail etc)
     so that postfix etc  pick up new certs after a roll
     Must be before dns restart - as once dns is restarted after roll
     only the new cert is advertised - whereas during the roll
     both curr + next are available via dns.
     So do dns last always.
    """
    logs = Log.logs

    logs('Checking non-DNS server reload/restarts\n', fg='dark_goldenrod')
    non_dns_okay = server_restarts_non_dns(ssl_mgr)

    #
    # After a roll, DNS must not drop the old TLSA records unless the
    # servers have picked up the new keys. Outside a roll, DNS changes
    # only add records (next) which is always safe.
    #
    if not non_dns_okay and (ssl_mgr.opts.roll or ssl_mgr.opts.next_to_curr):
        logs('Skipping DNS update: non-DNS restarts failed during roll\n', fg='red')
        return False

    logs('Checking DNS server reload/restart\n', fg='dark_goldenrod')
    if not server_restarts_dns(ssl_mgr):
        return False
    return non_dns_okay
