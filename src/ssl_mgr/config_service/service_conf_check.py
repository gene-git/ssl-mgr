# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Check class_svc has needed info
"""
from ssl_mgr.utils import Log
from ssl_mgr.crypto_hash import is_known_hash
from ssl_mgr.crypto_base import (ec_curve_lookup, ec_curve_names)

from .service_conf_data import ServiceConfData


def _check_x509(svc: ServiceConfData) -> bool:
    """
    X509 is required
    """
    is_okay = True
    logs = Log.logs

    if not svc.x509:
        logs(' Svc: missing X509 Section\n')
        is_okay = False
    else:
        if not svc.x509.CN:
            logs(' Svc: missing CN\n')
            is_okay = False

        if not svc.x509.O:
            logs(' Svc: missing O\n')
            is_okay = False

        if not svc.x509.C:
            logs(' Svc: missing C\n')
            is_okay = False

        #
        # CN is always added to the SAN list when the CSR is built,
        # so this is only a warning.
        #
        if svc.group.lower() != 'ca' and svc.x509.CN not in (svc.x509.sans or []):
            logs(f' Svc: Warning {svc.group}/{svc.service}: CN not in sans list (will be added)\n')
    return is_okay


def _check_keyopts(svc: ServiceConfData) -> bool:
    """
    KeyOpts is required
    """
    logs = Log.logs

    is_okay = True
    if svc.keyopts:
        ktype = str(svc.keyopts.ktype or '').lower()
        if not ktype:
            logs(' Svc: missing KeyOpts.ktype (rsa, ec, ml-dsa)\n')
            is_okay = False

        elif ktype == 'ec' and ec_curve_lookup(svc.keyopts.ec_algo) is None:
            logs(f' Svc: unsupported KeyOpts.ec_algo {svc.keyopts.ec_algo}'
                 f' (supported: {", ".join(ec_curve_names())})\n')
            is_okay = False

    else:
        logs(' Svc: missing KeyOpts Section\n')
        is_okay = False

    return is_okay


def _check_ca(svc: ServiceConfData) -> bool:
    """
    CA section required for services in the "ca" group
    (self-signed root or local intermediate).
    digest is optional (defaults to sha384, unused for EdDSA / ML-DSA).
    """
    logs = Log.logs
    is_ca_group = svc.group.lower() == 'ca'

    if not svc.ca:
        if is_ca_group:
            logs(' Svc: CA service missing "CA" section (sign_end_days)\n')
            return False
        return True

    is_okay = True
    try:
        days = int(svc.ca.sign_end_days)
    except (TypeError, ValueError):
        days = -1

    if days < 1:
        logs(f' Svc: CA sign_end_days must be >= 1 (got {svc.ca.sign_end_days})\n')
        is_okay = False

    if svc.ca.digest and not is_known_hash(svc.ca.digest):
        logs(f' Svc: CA unknown digest {svc.ca.digest} (e.g. sha256, sha384, sha512, sha3-384)\n')
        is_okay = False
    return is_okay


def check_svc(svc: ServiceConfData) -> bool:
    """
    Validate needed info is present
    """
    logs = Log.logs

    is_okay = True
    if not svc.name:
        logs(' Svc: missing name\n')
        is_okay = False

    if not _check_x509(svc):
        is_okay = False

    if not _check_keyopts(svc):
        is_okay = False

    if not _check_ca(svc):
        is_okay = False

    if not is_okay:
        logs(f' Svc: errors in config for {svc.group}/{svc.service}\n')
    return is_okay
