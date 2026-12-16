# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Push keys/certs to designated directory
 prod_cert_dir: defined in ssh-mgr.conf
"""
import shlex
from pathlib import Path

from pyconcurrent import run_prog

from ssl_mgr.utils import make_dir_path
from ssl_mgr.utils import Log
from ssl_mgr.config import ConfServ

from .ssl_mgr_data import SslMgrData
from .check_production_synced import check_production_synced


def _copy_local_prod(ssl_mgr: SslMgrData) -> bool:
    """
    Copy from certs/group/svc -> prod_cert_dir
    """
    logs = Log.logs
    logsv = Log.logsv

    prod_cert_dir_path = Path(ssl_mgr.opts.prod_cert_dir)
    if not prod_cert_dir_path.exists():
        if not make_dir_path(prod_cert_dir_path):
            logs(f'Error - Failed to make dir {prod_cert_dir_path}\n')
            return False

    #
    # copy groups 1 at a time
    #
    for (group_name, group) in ssl_mgr.groups.items():
        logsv(f'     ➤➤ prod {group_name}\n')
        prod_group_dir_path = prod_cert_dir_path / group_name

        if not group.to_production(prod_group_dir_path):
            return False
    return True


def _copy_local_to_remote(ssl_mgr: SslMgrData, host: str) -> bool:
    """
    Copy production certs/keys to remote server
     - Skip if host is not remote
    """
    # pylint: disable=duplicate-code
    #
    # Only do remote hosts
    #
    if host in (ssl_mgr.this_host, ssl_mgr.this_fqdn):
        # skip as already copied to myself (local) host
        return True

    logs = Log.logs
    #
    # copy contents to same remote dir
    #
    cert_dir = f'{ssl_mgr.opts.prod_cert_dir}/'
    remote_cert_dir = f'{host}:{cert_dir}'

    #
    # Cannot copy remote if cert_dir not absolute path:
    #
    if not Path(cert_dir).is_absolute():
        logs(f'  Error: remote copy must be absolute path : {cert_dir}\n')
        return False

    pargs = ['/usr/bin/rsync']
    pargs += ['-a', '--delete', '--mkpath', cert_dir, remote_cert_dir]

    if ssl_mgr.opts.debug:
        logs(f'  debug: {pargs}\n')
    else:
        logs(f'  Copying certs to remote {host}\n')
        test = ssl_mgr.opts.debug
        (retc, _sout, serr) = run_prog(pargs, test=test, verb=True)
        if retc != 0:
            logs(f'Error: copying certs to {remote_cert_dir} : {serr}\n')
            return False
    return True


def _pending_dir(ssl_mgr: SslMgrData) -> Path:
    """
    Directory of marker files - one per remote host whose last copy failed.
    Lets the next run retry even when nothing else changed.
    """
    return Path(ssl_mgr.opts.top_dir) / 'certs' / '.remote-pending'


def _remote_pending_hosts(ssl_mgr: SslMgrData) -> list[str]:
    """ hosts with a failed (pending) remote copy """
    pdir = _pending_dir(ssl_mgr)
    if not pdir.is_dir():
        return []
    return sorted(item.name for item in pdir.iterdir() if item.is_file())


def _set_remote_pending(ssl_mgr: SslMgrData, host: str, pending: bool):
    """ mark / clear host as needing a remote copy """
    if ssl_mgr.opts.debug:
        return
    marker = _pending_dir(ssl_mgr) / host
    try:
        if pending:
            marker.parent.mkdir(parents=True, exist_ok=True)
            marker.touch()
        else:
            marker.unlink(missing_ok=True)
    except OSError as exc:
        Log.logs(f'Warning: remote pending marker {marker}: {exc}\n')


def _copy_to_server(ssl_mgr: SslMgrData, serv_class: ConfServ, servers_done: set[str]):
    """
    Copy production certs to server
    """
    logs = Log.logs

    if not (serv_class and serv_class.servers):
        return True

    if serv_class.skip_prod_copy:
        logs('  skip_prod_copy set - skipping\n')
        return True

    okay = True
    for host in serv_class.servers:
        if host in servers_done:
            continue
        servers_done.add(host)
        if _copy_local_to_remote(ssl_mgr, host):
            _set_remote_pending(ssl_mgr, host, False)
        else:
            _set_remote_pending(ssl_mgr, host, True)
            okay = False
    return okay


def _post_copy_command(ssl_mgr: SslMgrData):
    """
    After certs are copied run any post_copy_cmd programs
    post_copy_cmd ~ [[host1, command1], [host2, command2], ..]
    Each command is run locally and passed host as argument
    Config check validates post_copy_cmd is either empty/None
    or list of items - each item a list of 2 [host, cmd] elems
    NB
      command failures are treated as non-fatal. Log and continue
      We dont want one failure to prevent the remainder of things being done.
    """
    logs = Log.logs

    num_fails = 0

    if not ssl_mgr.opts.post_copy_cmd:
        return 0

    for (host, cmd) in ssl_mgr.opts.post_copy_cmd:
        pargs = shlex.split(cmd) + [host]
        if ssl_mgr.opts.debug:
            logs(f'  debug: {pargs}\n')
        else:
            logs(f'  Post Copy : [{host}, {cmd}]\n')
            test = ssl_mgr.opts.debug
            (retc, _sout, _serr) = run_prog(pargs, test=test, verb=True)
            if retc != 0:
                logs(f'Error: {pargs} - continuing\n')
                num_fails += 1
    return num_fails


def certs_to_production(ssl_mgr: SslMgrData) -> bool:
    """
    1) Keys/certs are copied to prod_cert_dir defined in ssm-mgr.conf.
     - saved to: <prod_cert_dir>/<apex_domain>/<service>/xxx.pem
     - apex_domain = group_name

    2) Copy to all other servers (skipping _self)
    """
    logs = Log.logs
    #
    # Check if any changes
    #
    logs('Certs to production: checking for changes\n', adash=True, fg='dark_goldenrod')
    changes = ssl_mgr.changes
    do_copy: bool = False
    if (changes.any.cert_changed or changes.any.dns_changed or ssl_mgr.opts.certs_to_prod):
        #
        # check state machine
        #
        logs('    : Changes => copy certs/dns to production\n')
        do_copy = True

    elif not check_production_synced(ssl_mgr):
        #
        # Double check by checking the actual files
        #
        logs('    : production needs sync => copy certs/dns to production\n')
        do_copy = True

    else:
        pending = _remote_pending_hosts(ssl_mgr)
        if pending:
            #
            # A previous remote copy failed - retry and restart servers
            #
            logs(f'    : retry failed remote copy => {pending}\n')
            ssl_mgr.opts.force_server_restarts = True
            do_copy = True

    if not do_copy:
        logs(f'{"":8s} : No changes\n')
        return True

    #
    # copy everything in prod_cert_dir on this machine
    #
    if not _copy_local_prod(ssl_mgr):
        return False

    #
    # List of server types we know about
    #
    server_types = ('smtp', 'imap', 'web', 'other')
    servers_done: set[str] = set()
    for stype in server_types:
        server = getattr(ssl_mgr.opts, stype)
        if not _copy_to_server(ssl_mgr, server, servers_done):
            logs('Error: remote copy failed - will retry on next run\n')
            return False

    #
    # Run any post copy commands
    #
    logs('  Running post_copy_cmd:\n')
    num_fails = _post_copy_command(ssl_mgr)
    if num_fails > 0:
        logs(f'Warning: {num_fails} post copy command(s) failed\n')

    return True
