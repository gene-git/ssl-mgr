# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Crypto primative - certs
"""
# pylint: disable=too-many-return-statements
from cryptography.x509 import load_pem_x509_certificate
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from ssl_mgr.crypto_base import (save_chain_pem, save_fullchain_pem, save_cert_pem)
from ssl_mgr.crypto_csr import SslCsrData
from ssl_mgr.utils import Log

from .ca_local import CALocal
from .cert_build import build_signed_cert


def sign_cert_local(db_dir: str,
                    ca_local: CALocal,
                    ssl_csr: SslCsrData
                    ) -> tuple[bytes, bytes]:
    """
    cert signed by our own local CA (itself signed by a local root).

    Have CA make a signed cert from CSR
    """
    logs = Log.logs
    myname = 'local_sign_cert'

    if not ca_local.okay or ca_local.cert is None or ca_local.svc is None:
        logs(f'Error {myname}: CA has no current certificate\n')
        return (b'', b'')

    ca_svc = ca_local.svc
    ca_cert_data = ca_local.cert

    if not ca_cert_data.key or not ca_cert_data.key.privkey_pem:
        logs(f'Error {myname}: Signing CA has no private key\n')
        return (b'', b'')
    ca_key = load_pem_private_key(ca_cert_data.key.privkey_pem, password=None)

    if not ca_cert_data.cert:
        logs(f'Error {myname}: Signing CA has no cert\n')
        return (b'', b'')
    ca_cert = load_pem_x509_certificate(ca_cert_data.cert)

    #
    # Our chain is CA fullchain; our fullchain is cert + chain
    #
    chain_pem = ca_cert_data.fullchain
    if not chain_pem:
        logs(f'Error {myname}: Signing CA has no fullchain\n')
        return (b'', b'')

    csr = ssl_csr.csr
    if not csr:
        logs(f'Error {myname}: Missing CSR cannot proceed\n')
        return (b'', b'')

    if not ca_svc.ca:
        logs(f'Error {myname}: CA service config is missing "CA" section\n')
        return (b'', b'')

    digest = ca_svc.ca.digest or 'sha384'
    cert = build_signed_cert(csr, ca_cert.subject, ca_key, ca_svc.ca.sign_end_days,
                             digest=digest, issuer_not_after=ca_cert.not_valid_after_utc)
    if not cert:
        return (b'', b'')

    cert_pem = cert.public_bytes(encoding=serialization.Encoding.PEM)
    fullchain_pem = cert_pem + chain_pem

    save_cert_pem(cert_pem, db_dir)
    save_chain_pem(chain_pem, db_dir)
    save_fullchain_pem(fullchain_pem, db_dir)

    return (cert_pem, chain_pem)
