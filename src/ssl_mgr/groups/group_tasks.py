# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
  group tasks
"""
from pathlib import Path

from ssl_mgr.dns_base import dns_file_hash
from ssl_mgr.services import Service
from ssl_mgr.utils import Log

from .group_data import GroupData
from .tlsa_update_domain import tlsa_update_domain
from .tlsa_to_prod import tlsa_to_production


def check_tlsa_changed(group: GroupData) -> bool:
    """
    get hash of current tlsa file
    """
    group.tlsa_hash_after = dns_file_hash(group.tlsa_path)
    if group.tlsa_hash_after != group.tlsa_hash_before:
        return True
    return False


def group_to_production(group: GroupData, prod_group_dir: str | Path) -> bool:
    """
    Copy all certs/keys -> production area:
        <prod_group_dir>/<service>/xxx.pem
    """
    logs = Log.logs
    logs(f'\n{group.grp_name} : to production\n', fg='green3')
    logs('\n')

    for svc in group.services:
        svc_name = svc.svc_name
        svc_dir_path = Path(prod_group_dir) / svc_name

        svc.to_production(svc_dir_path)
        if not svc.okay:
            group.okay = False

    if not tlsa_update_domain(group):
        group.okay = False
        return False

    if not tlsa_to_production(group, prod_group_dir):
        group.okay = False
    return group.okay


def cleanup(_group: GroupData):
    """
    ask each service to clean itself
    """


def execute_tasks_one_svc(group: GroupData, svc: Service) -> bool:
    """
    Do the requested tasks
    """
    # pylint: disable=too-many-return-statements,too-many-branches
    if not group.okay:
        return False
    #
    # Order tasks: key, csr, cert then next-to-curr
    #
    logsv = Log.logsv
    tasks = group.task_mgr.tasks

    if tasks.status:
        logsv('    cert status\n')
        if not svc.cert_status():
            return False

    if tasks.new_next:
        logsv('    new next\n')
        if not svc.new_next():
            return False

    if tasks.new_keys:
        logsv('    new key pair\n')
        if not svc.new_key_pair():
            return False

    if tasks.copy_curr_to_next:
        logsv('    curr to next\n')
        if not svc.copy_curr_to_next():
            return False

    if tasks.new_csr:
        logsv('    new csr\n')
        if not svc.new_csr():
            return False

    if tasks.new_cert:
        logsv('    new cert\n')
        if not svc.new_cert():
            return False

    if tasks.renew_cert:
        logsv('    renew cert\n')
        if not svc.renew_cert():
            return False

    if tasks.next_to_curr:
        logsv('    next to curr\n')
        if not svc.next_to_curr():
            return False

    if tasks.roll_next_to_curr:
        logsv('    roll next to curr\n')
        if not svc.roll_next_to_curr():
            return False

    return True


def execute_tasks(group: GroupData) -> bool:
    """
    Do the requested tasks
    """
    # pylint: disable=too-many-return-statements,too-many-branches
    if not group.okay:
        return False

    logs = Log.logs
    logsv = Log.logsv

    logs('\n')
    logs(f'{group.grp_name}\n', fg='green3')

    #
    # Order tasks: key, csr, cert then next-to-curr
    # Do all tasks for 1 service
    #
    tasks = group.task_mgr.tasks

    # track if any certs changed
    change = group.change

    spaces: str = 12 * ' '
    spaces2: str = 14 * ' '
    for svc in group.services:
        logs(f'  {svc.svc_name}\n', fg='cyan2')

        if tasks.renew_cert:
            (is_time_to_renew, expires_text) = svc.time_to_renew()

            # renew_cert() logs the expiration when renewing
            if not is_time_to_renew:
                logs(spaces + expires_text + '\n')
                continue

        if not execute_tasks_one_svc(group, svc):
            group.okay = False
            return False

        # check if one or both of curr/next cert changed
        (curr_changed, next_changed) = svc.check_cert_changed()
        if curr_changed:
            change.curr_cert_changed = True

        if next_changed:
            change.next_cert_changed = True

        if curr_changed or next_changed:
            # add_svc_name() marks group cert_changed as well
            change.add_svc_name(svc.svc_name)
            txt1 = f'{svc.svc_name} (curr, next)'
            txt2 = f'({curr_changed}, {next_changed})'
            logsv(f'{spaces2}cert changed: {txt1} = {txt2}' + '\n')

    #
    # update domain level tlsa  file
    #
    if not tlsa_update_domain(group):
        group.okay = False
        return False
    #
    # track whether:
    #   - any cert changed in group.cert_changed
    #   - tlsa changed in group.tlsa_changed
    #
    if check_tlsa_changed(group):
        change.set_tlsa_changed()

    #
    # NB: copying tlsa to dns server dirs is done by the application
    # in the final DNS step (after production copy and server restarts).
    #

    # group.cleanup()

    return group.okay
