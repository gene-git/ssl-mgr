# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
  ssl-mgr application command line options
  options:
   - Application works on one or more group-service pairs.
   - Doing multiples, allows a single DNS update which is more efficient.
   - group services pairs are passedon command line:
     group[:service1,service_2,...] group2[:...
    Services are required - special service 'ALL'
    means all available services will be processed
"""
from typing import (Any)
import argparse
from rich_argparse import RawTextRichHelpFormatter

from ssl_mgr.utils import Log
from .opts import get_available_options


def _split_group_services(grp_svcs: str) -> tuple[str, list[str]]:
    """
    Split group[:svc1, svc2,...]
     - service must be given - or use 'all'
    """
    group: str = ''
    services: list[str] = []

    gs_split = grp_svcs.partition(':')
    group = gs_split[0]
    if not group:
        return (group, services)
    service_string = gs_split[2]
    if service_string:
        services = service_string.split(',')

    return (group, services)


def _parse_groups_services(all_grps_svcs: list[str]) -> dict[str, list[str]]:
    """
    Parse list of grp_svcs from command line
        grp1:svc1,svc2,... grp2:svc1,svc2,...
    Return dictionary keyed by group name => list of service names
       {grp1 : [svc1, svc2, ...],
        grp2 : [svc1. svc2, ...].
        ...
       }
    """
    group_svcs: dict[str, list[str]] = {}
    if not all_grps_svcs:
        return group_svcs

    for grp_svcs in all_grps_svcs:
        (group, svcs) = _split_group_services(grp_svcs)
        if not group or not svcs:
            Log.logs(f'Warning: ignoring "{grp_svcs}" - use group:svc1,svc2 or group:ALL\n')
            continue
        if group not in group_svcs:
            group_svcs[group] = []
        group_svcs[group] += svcs

    return group_svcs


def parse_options() -> dict[str, Any]:
    """
    Parse command line and return dictionary of options
      Support for dev mode which adds more options.
      ssl-mgr [dev] (dev options)
    """
    # pylint: disable=too-many-locals

    #
    # Get available options
    #
    (prog, desc, epilog, argv, avail_opts) = get_available_options()

    #
    # Parse options used
    #
    par = argparse.ArgumentParser(description=desc,
                                  epilog=epilog,
                                  prog=prog,
                                  formatter_class=RawTextRichHelpFormatter,
                                  argument_default=argparse.SUPPRESS,
                                  )

    for opt in avail_opts:
        opt_list, kwargs = opt
        if isinstance(opt_list, str):
            par.add_argument(opt_list, **kwargs)
        else:
            par.add_argument(*opt_list, **kwargs)

    #
    # Save as dictionary
    #  - argument_default=SUPPRESS means only options actually given
    #    on the command line are present. This lets them override config.
    #
    parsed = par.parse_args(argv)
    opt_dict: dict[str, Any] = {}
    if parsed:
        for (opt, val) in vars(parsed).items():
            opt_dict[opt] = val

    #
    # Positional args are list of [groups:services, ...]
    #
    grps_svcs = opt_dict.pop('grps_svcs', None)
    if grps_svcs:
        parsed_grps_svcs = _parse_groups_services(grps_svcs)
        if parsed_grps_svcs:
            opt_dict['grps_svcs'] = parsed_grps_svcs
        else:
            par.error('groups must be given as group:svc1,svc2 (or group:ALL)')

    #
    # 3.14 deprecated argparse.add_argument 'type' field
    #
    for key in ('clean_keep', 'min_roll_mins'):
        if key in opt_dict:
            try:
                opt_dict[key] = int(opt_dict[key])
            except (TypeError, ValueError):
                par.error(f'--{key.replace("_", "-")} must be an integer')

    return opt_dict
