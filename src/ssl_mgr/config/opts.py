# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
ssl-mgr application command line options
options:
 - Application works on one or more group-service pairs.
 - Doing multiples, allows a single DNS update which is more efficient.
 - group services pairs are passedon command line:
   group[:service1,service_2,...] group2[:...
   Services are required - special service 'ALL' means
   all available services will be processed
"""
# pylint: disable=line-too-long, too-many-statements
import sys
from pathlib import Path

type Opt = tuple[str | tuple[str, str], dict[str, str]]


def get_available_options():
    """
    List of command line options for argparse
    2 kinds of options
     * standard
       Normal production use: renew, roll-2, status, ...)
     * dev
       development mode adds access to all options
       such as new-keys, new-csr, new-cert etc.

    Returns list of options: [opt1, opt2, ...]

    Each opt is to be used with argparse:
    We dont want any default values since command line is parsed
    before the config files, and overrides from command line
    must only happen if user explicitly sets them
    """

    std_opts: list[Opt] = []
    dev_opts: list[Opt] = []

    ohelp = 'Clean up all grps/svcs not just active domains'
    std_opts.append((('-clean-all', '--clean-all'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Update any config files using earlier format. Old files saved to conf.d.backups'
    std_opts.append((('-config-update', '--config-update'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'debug mode : print but dont do it'
    std_opts.append((('-d', '--debug'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'dns: Use script to sign zones & restart primary'
    ohelp += '\nSee config dns.restart_cmd'
    std_opts.append((('-dns', '--dns-refresh'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Forces renew / roll / prod check'
    std_opts.append((('-f', '--force'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Letsencrypt --dry-run'
    std_opts.append((('-n', '--dry-run'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Reuse curr key with renew.'
    ohelp += 'tlsa unchanged if using selector=1 (pubkey)'
    std_opts.append((('-r', '--reuse'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Renew keys/csr/cert keep in next (config renew_expire_days)'
    std_opts.append((('-renew', '--renew'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Roll Phase : Make next the new curr and copy to production'
    ohelp += '\nRefresh dns if needed'
    std_opts.append((('-roll', '--roll'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Only roll if next is older than this'
    std_opts.append((('-roll-mins', '--min-roll-mins'), {'help': ohelp}))

    ohelp = 'Display cert status. With --verb shows more info'
    std_opts.append((('-s', '--status'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Style for messages written to stdout: unicode, ascii.color, ascii, html'
    std_opts.append((('-style', '--style'), {'help': ohelp}))

    ohelp = 'Letsencrypt --test-cert'
    std_opts.append((('-t', '--test'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Clean database dirs keeping newest N (see --clean-all)'
    std_opts.append((('-clean-keep', '--clean-keep'), {'help': ohelp}))

    ohelp = 'More verbose output'
    std_opts.append((('-v', '--verb'), {'help': ohelp, 'action': 'store_true'}))

    #
    # Positional Args
    #
    ohelp = 'List groups/services: grp1:[sv1, sv2,...] grp2:[ALL] ... '
    ohelp += 'Default is taken from config'
    std_opts.append((('grps_svcs'), {'help': ohelp, 'nargs': '*'}))

    #
    # Dev only options (must be separate list)
    #
    dev_opts = std_opts.copy()

    ohelp = 'Make new next/cert'
    dev_opts.append((('-cert', '--new-cert'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Make next CSR'
    dev_opts.append((('-csr', '--new-csr'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Copy curr key to next (used by --reuse)'
    dev_opts.append((('-copy', '--copy-csr'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Forces server restarts even if not needed'
    dev_opts.append((('-fsr', '--force-server-restarts'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Make next new keys'
    dev_opts.append((('-keys', '--new-keys'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Move next to curr'
    dev_opts.append((('-ntoc', '--next-to-curr'), {'help': ohelp, 'action': 'store_true'}))

    ohelp = 'Copy keys/certs : (mail, web, tlsa, etc)'
    dev_opts.append((('-certs-prod', '--certs-to-prod'), {'help': ohelp, 'action': 'store_true'}))

    std_opts.sort(key=lambda item: item[0][0].lower())
    dev_opts.sort(key=lambda item: item[0][0].lower())

    prog = Path(sys.argv[0]).name

    if len(sys.argv) > 1 and sys.argv[1] == 'dev':
        desc = 'SSL Manager Dev Mode'
        epilog = 'For standard options drop "dev" as 1st argument'
        argv = sys.argv[2:]
        opts = dev_opts
    else:
        desc = 'SSL Manager'
        epilog = 'For dev options add "dev" as 1st argument'
        argv = sys.argv[1:]
        opts = std_opts

    return (prog, desc, epilog, argv, opts)
