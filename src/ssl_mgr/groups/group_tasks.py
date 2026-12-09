# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
  group tasks
"""
import os

from ssl_mgr.dns_base import dns_file_hash
from ssl_mgr.services import Service
from ssl_mgr.utils import Log

from .group_data import GroupData
from .tlsa_update_domain import tlsa_update_domain
from .tlsa_to_prod import tlsa_to_production
from .tlsa_to_dns_serv import tlsa_copy_to_dns_serv


def check_tlsa_changed(group: GroupData) -> bool:
    """
    get hash of current tlsa file
    """
    group.tlsa_hash_after = dns_file_hash(group.tlsa_path)
    if group.tlsa_hash_after != group.tlsa_hash_before:
        return True
    return False


def group_to_production(group: GroupData, prod_group_dir: str) -> bool:
    """
    Copy all certs/keys -> production area:
        <prod_group_dir>/<service>/xxx.pem
    """
    logger = Log()
    logger.logs(f'\n{group.grp_name} : to production\n', fg='green3')
    logger.logs('\n')

    for svc in group.services:
        svc_name = svc.svc_name
        svc_dir = os.path.join(prod_group_dir, svc_name)
        svc.to_production(svc_dir)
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
    logger = Log()
    logsv = logger.logsv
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
        logsv('    new CSR\n')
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

    logger = Log()
    logs = logger.logs
    logsv = logger.logsv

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
    for svc in group.services:
        logs(f'  {svc.svc_name}\n', fg='cyan2')

        if tasks.renew_cert:
            (is_time_to_renew, expires_text) = svc.time_to_renew()

            if not is_time_to_renew:
                logs(spaces + expires_text + '\n')
                continue
            logsv(spaces + expires_text + '\n')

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
            change.cert_changed = True

        if change.cert_changed:
            change.add_svc_name(svc.svc_name)
            txt1 = f'{svc.svc_name} (curr, next)'
            txt2 = f' ({curr_changed}, {next_changed})'
            logsv(f'  cert changed: {txt1} = {txt2}' + '\n')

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

    if change.tlsa_changed:
        logsv('  TLSA changed - updating server dns zone fileu' + '\n')
        if not tlsa_copy_to_dns_serv(group):
            group.okay = False
            return False

    # group.cleanup()

    return group.okay
