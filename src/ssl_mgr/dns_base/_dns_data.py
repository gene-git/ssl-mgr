# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
DNS tools
"""
# pylint: disable=invalid-name, too-many-instance-attributes
# pylint: disable=too-many-branches
# pylint: disable=too-many-positional-arguments, too-many-arguments
# pylint: disable=too-few-public-methods
import dns

from ssl_mgr.utils import is_valid_cidr
from ssl_mgr.utils import Log

from .dns import dns_resolver
from .dns import auth_nameservers
from .dns import dns_query


def _mx_host_dict(mx_hosts_raw: list[str]) -> dict[str, str]:
    """
    Map list of "prio host" to dictionary
     - key = prio
     - val = host
    """
    mx_hosts = {}
    for item in mx_hosts_raw:
        parts = item.split()
        if len(parts) != 2:
            continue
        (prio, host) = parts
        # several MX can share a priority - keep them all
        key = prio
        num = 1
        while key in mx_hosts:
            key = f'{prio}.{num}'
            num += 1
        mx_hosts[key] = host
    return mx_hosts


class SslDnsData:
    """
    dns class for validating when dns has flushed acme validation TXT records
    Each instance is associated with one domain name for which we will be
    checking it's authoritative name servers for the challenge records.
    """
    def __init__(self,
                 apex_domain: str,
                 dns_primary: str,
                 dns_port: int,
                 check_delay: int,
                 check_xtra_ns: list[str]):
        """
        domain
            domain whose authoritative NS will be queried to confirm
            DNS acme challenges are flushed to all the NS

        dns_primary:dns_port
            dns server that can provide dns as seen from internet
            used to get a list of authoritative nameservers for 'apex_domain'
            IPs are looked up using standard dns recursive stub resolver.
        We initialize:
            resolver = standard default system caching resolver
            ns_reszolvers = dictionary of resolvers using each
                            authoritative name server
        """
        self.apex_domain: str = apex_domain
        self.primary: str = dns_primary
        self.port: int = dns_port
        self.auth_ns: dict[str, str] = {}
        self.resolvers: dict[str, dns.resolver.Resolver] = {}
        self.checks: dict[str, bool] = {}
        self.mx_hosts: dict[str, str] = {}

        self.check_delay: int = -1
        self.xtra_ns: list[str] = []
        self.okay: bool = True

        if check_delay and check_delay > 0:
            self.check_delay = check_delay

        #
        # system default name server
        #
        self.stub_resolver = dns_resolver()

        #
        # get IP of primary if passed in as domain
        #
        dns_ips: list[str] = [dns_primary]
        if not is_valid_cidr(dns_primary):
            dns_ips = dns_query(self.stub_resolver, dns_primary, 'A')
            if not dns_ips:
                Log.logs(f'Error: unable to resolve dns primary server {dns_primary}\n')
                self.okay = False

        self.primary_resolver = dns_resolver(dns_ips, dns_port)

        # get the list of authoritative name servers
        self.auth_ns = auth_nameservers(apex_domain,
                                        self.primary_resolver,
                                        self.stub_resolver)
        if not self.auth_ns:
            Log.logs(f'Warning: unable to get auth nameservers for {apex_domain}\n')
            # self.okay = False
            # return

        # add any extra nameserver ips to check
        if check_xtra_ns:
            for xns in check_xtra_ns:
                if is_valid_cidr(xns):
                    self.xtra_ns.append(xns)
                else:
                    dns_ips = dns_query(self.stub_resolver, xns, 'A')
                    self.xtra_ns += dns_ips

        #
        # Set up resolvers without caching for each auth ns and each xtra_ns
        #  - auth_ns : name:ip
        #  - xtra_ns:  ip:ip
        #
        for (ns, ip) in self.auth_ns.items():
            self.resolvers[ns] = dns_resolver(ip, port=53)
            self.checks[ns] = False

        for ip in self.xtra_ns:
            ns = ip
            if ns not in self.resolvers:
                self.resolvers[ns] = dns_resolver(ip, port=53)
                self.checks[ns] = False

        if self.primary_resolver and self.apex_domain:
            mx_hosts = dns_query(self.primary_resolver, self.apex_domain, 'MX')
            #
            # mx_hosts = ['10 a.com', '20 b.com' ..]
            #  => {'10' : 'a.com', '20' : 'b.com', ..]
            #
            if mx_hosts:
                self.mx_hosts = _mx_host_dict(mx_hosts)
