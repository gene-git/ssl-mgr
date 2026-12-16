# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
DNS tools
"""
# pylint: disable=invalid-name,line-too-long,too-many-locals
import time

from ssl_mgr.utils import Log

from .dns import dns_serial, dns_query
from ._dns_data import SslDnsData


def _wait_time_by_try(num_tries: int) -> int:
    """
    Returns seconds to wait
    """
    if num_tries < 3:
        return 5

    if num_tries < 5:
        return 10

    if num_tries < 10:
        return 30

    if num_tries < 20:
        return 60

    if num_tries < 40:
        return 90

    return 120


def serial_newer_or_same(serial: int, reference: int) -> bool:
    """
    RFC 1982 serial number arithmetic (32 bit):
    True if serial == reference or serial is newer than reference.
    A newer serial can happen if the zone was updated again meanwhile.
    """
    if serial == reference:
        return True
    diff = (int(serial) - int(reference)) % (1 << 32)
    return 0 < diff < (1 << 31)


def check_acme_challenges(ssl_dns: SslDnsData, challenges: list[tuple[str, str]]) -> bool:
    """
    Wait until all authoritative servers have the correct acme-chellenge RR
    challenges is list of (domain, validation) pairts.
    where each domain is the apex domain or any subdomain of it.
    For wildcards strip off leading .*
    ssl_dns.domain must be the apex domain of this domain
    Returns True if all servers up to date.
    Mathod:
        - check primary domain has all the challenges - just a sanity check.
        - get SOA serial number
        - check all nameservers (authoritative plus xtra) have correct serial
    """
    #
    # Pre check delay
    #
    logs = Log.logs

    check_delay = ssl_dns.check_delay
    if check_delay > 0:
        logs(f'check_acme_challenge pre check delay: {check_delay}\n')
        time.sleep(check_delay)

    #
    # Confirm primary has the challenges
    # (should never fail)
    #
    primary_ok = check_primary_challenges(ssl_dns, challenges)
    if not primary_ok:
        # ug - wait a minute and try again .. should not happen
        time.sleep(60)
        primary_ok = check_primary_challenges(ssl_dns, challenges)

    if not primary_ok:
        txt = 'primary missing challenges! Should never happen FATAL'
        logs(f'dns check_acme: {txt}\n')
        return False

    #
    # Check all nameservers
    #
    updated = check_nameservers_updated(ssl_dns)
    return updated


def check_primary_challenges(ssl_dns: SslDnsData, challenges: list[tuple[str, str]]) -> bool:
    """
    Confirm that primary server has all current challanges
    challenges is a list of (domain, validation) pairs
    """
    logs = Log.logs
    logs('  check_acme: check primary has challenges\n')

    primary = ssl_dns.primary_resolver
    num_challenges = len(challenges)
    num_matched = 0
    for (domain, validation) in challenges:
        query = f'_acme-challenge.{domain}.'
        rrs = dns_query(primary, query, 'TXT')
        if rrs:
            for rr in rrs:
                if validation in rr:
                    num_matched += 1
                    break

    if num_matched == num_challenges:
        logs('  primary up to date\n')
        return True
    return False


def check_nameservers_updated(ssl_dns: SslDnsData) -> bool:
    """
    Check each nameserver has current serial
    """
    log = Log.log
    logs = Log.logs

    logs('  check_acme: checking nameservers updated\n')
    #
    # Get primary serial
    #
    apex_domain = ssl_dns.apex_domain
    primary = ssl_dns.primary_resolver
    serial_primary = dns_serial(primary, apex_domain)
    if not serial_primary:
        logs(f'Err: unable to get SOA serial for {apex_domain} from primary\n')
        return False

    #
    # Check all resolvers have correct serial
    #
    wait_time = 5
    max_tries = 50      # approx 1 hour
    all_done = False
    pending = list(ssl_dns.resolvers.keys())
    done = []

    #
    # Each "try" is one check of every authorized plus xtra name servers
    #
    num_tries = 0

    log('Checking nameservers for current acme-challenges\n')
    while not all_done:
        for (ns, resolver) in ssl_dns.resolvers.items():
            #
            # check all the authorized name servers
            #
            if ns in done:
                continue

            serial = dns_serial(resolver, apex_domain)
            if serial:
                if serial_newer_or_same(serial, serial_primary):
                    done.append(ns)
                    pending.remove(ns)
                    logs(f' {ns} ok {serial_primary}\n')
                else:
                    log(f' {ns} serial {serial} older than {serial_primary}\n')
            else:
                logs(f' ns {ns} failed to get serial\n')

        if len(pending) < 1:
            all_done = True
            break

        logs(f' pending: {pending} try {num_tries}\n')
        num_tries += 1
        if num_tries >= max_tries:
            txt = f'{apex_domain}: {pending}'
            logs(f'Err: nameserver(s) not updated: {txt}\n')
            return False

        wait_time = _wait_time_by_try(num_tries)
        logs(f' wait: {wait_time}\n')
        time.sleep(wait_time)

    return True
