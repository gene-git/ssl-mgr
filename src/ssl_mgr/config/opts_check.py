# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Basic checks on config and options
"""
import re
from pathlib import Path
from ssl_mgr.utils import Log

from ._opts_data import SslOptsData

#
# group (apex domain or "ca") and service names are used in paths and in
# the certbot --manual-auth-hook command line (run via a shell).
#
_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')


def valid_name(name: str) -> bool:
    """ True if name is safe for use as group/service name """
    return bool(name) and bool(_NAME_RE.match(name)) and '..' not in name


def _check_dns(opts: SslOptsData):
    """
    need server/port
    """
    okay = True
    logs = Log.logs
    if not opts.dns:
        txt = 'TLSA, acme DNS-01 et al not supported'
        logs(f'Warning: DNS Missing from config: {txt}\n')

    return okay


def check_dns_primary(opts: SslOptsData):
    """
    need server/port
    """
    okay = True
    logs = Log.logs

    if not opts.dns_primary:
        # DNS is optional (only needed for dns-01 and DANE TLSA)
        Log.logsv('Note: no dns_primary in config (needed for dns-01 / DANE)\n')
        return True

    if not isinstance(opts.dns_primary, list):
        logs('Error: config dns_primary must be a list of tables\n')
        return False

    for primary in opts.dns_primary:
        domain = primary.get('domain')
        server = primary.get('server')
        port = primary.get('port')
        if not domain or not server or not port:
            txt = f'{domain} {server} {port}'
            logs(f'Error: config dns_primary bad item : {txt}\n')
            okay = False
    return okay


def _check_post_copy_command(opts: SslOptsData):
    """
    Check copy command syntax
    """
    logs = Log.logs

    if not opts.post_copy_cmd:
        return True

    if not isinstance(opts.post_copy_cmd, list):
        logs('Error: post_copy_cmd must be a list\n')
        return False

    okay = True
    for item in opts.post_copy_cmd:
        if not (isinstance(item, list) and len(item) == 2 and all(item)):
            txt = f'[host, cmd] not {item}'
            logs(f'Error: post_copy_cmd element must be {txt}\n')
            okay = False
            continue
    return okay


def check_cainfo(opts: SslOptsData) -> bool:
    """
    Check at least one CA is in ca-info.conf
    """
    logs = Log.logs

    if not opts.ca_infos:
        logs('Error: no certicate authority infos found (ca-info.conf)\n')
        return False

    for (name, ca_info) in opts.ca_infos.ca_infos.items():
        if ca_info.ca_preferred_chain:
            logs(f'Warning: CA "{name}": ca_preferred_chain not recommended with "Gen Y" certs\n')
    return True


def check_options(opts: SslOptsData):
    """
    Check when called by sslm-mgr
    """
    okay = True
    if not _check_dns(opts):
        okay = False

    if not check_cainfo(opts):
        okay = False

    logs = Log.logs

    if not opts.prod_cert_dir:
        logs('Error: Missing prod_cert_dir in config\n')
        okay = False

    if not opts.grps_svcs:
        logs('Warning: No groups/services provided\n')

    clean_keep_min = 1
    if opts.clean_keep < clean_keep_min:
        txt = f'{opts.clean_keep} resetting to {clean_keep_min}'
        logs(f'Info: clean_keep too small {txt}\n')
        opts.clean_keep = max(opts.clean_keep, clean_keep_min)

    if not _check_post_copy_command(opts):
        okay = False

    return okay


def check_options_cbot_hook(opts: SslOptsData):
    """
    Check when called by sslm-auth-hook
    """
    okay = True
    if not _check_dns(opts):
        okay = False

    if not check_dns_primary(opts):
        okay = False

    if not (opts.dns and opts.dns.acme_dir):
        Log.logsv('Note: no dns.acme_dir in config (needed for acme dns-01)\n')

    return okay


def check_options_group(group_name: str, services: list[str], opts: SslOptsData) -> bool:
    """
    Confirm group has service configs
    SslMgr() ignores any group with no services.
    """
    logs = Log.logs
    okay = True

    if not valid_name(group_name):
        logs(f'Error: invalid group name "{group_name}" (allowed: letters digits . _ -)\n')
        return False

    group_dir_path = Path(opts.conf_dir) / group_name

    if not group_dir_path.is_dir():
        logs(f'Error: No such group - directory missing {group_dir_path}\n')
        okay = False

    if not services:
        logs(f'Error: Group {group_name} missing services\n')
        okay = False

    if not check_dns_primary(opts):
        okay = False

    for svc_name in services:
        if svc_name in ('*', 'ALL'):
            continue

        if not valid_name(svc_name):
            logs(f'Error: invalid service name "{svc_name}" (allowed: letters digits . _ -)\n')
            okay = False
            continue

        svc_file_toml = group_dir_path / svc_name
        svc_file = svc_file_toml.with_name(f'{svc_name}.yaml')
        if not (svc_file.is_file() or svc_file_toml.is_file()):
            logs(f'Error No config for {group_name}:{svc_name}\n')
            okay = False
    return okay
