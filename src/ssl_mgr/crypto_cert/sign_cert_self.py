# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Crypto primative - certs
"""
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from ssl_mgr.utils import Log
from ssl_mgr.crypto_base import (save_chain_pem, save_fullchain_pem, save_cert_pem)
from ssl_mgr.crypto_csr import SslCsrData

from ._cert_data import CertData
from .cert_build import build_signed_cert


def _sign_cert_self(ssl_cert: CertData, ssl_csr: SslCsrData) -> bytes:
    """
    Self signed root cert - not signed (other than self)
    """
    logs = Log.logs

    svc = ssl_cert.svc
    if not ssl_cert.key or not ssl_cert.key.privkey_pem:
        logs('Error: Missing private key for self signed cert\n')
        return b''

    key = load_pem_private_key(ssl_cert.key.privkey_pem, password=None)

    csr = ssl_csr.csr
    if not csr:
        logs('Error: Missing CSR for self signed cert\n')
        return b''

    if not svc.ca:
        logs('Error: self signed cert requires a "CA" section in service config\n')
        return b''

    digest = svc.ca.digest or 'sha384'
    cert = build_signed_cert(csr, csr.subject, key, svc.ca.sign_end_days, digest=digest)
    if not cert:
        return b''

    return cert.public_bytes(encoding=serialization.Encoding.PEM)


def sign_cert_self(ssl_cert: CertData,
                   db_dir: str,
                   ssl_csr: SslCsrData
                   ) -> tuple[bytes, bytes]:
    """
    A root cert is not signed by another CA.
    Its just a self-signed cert.
    """
    cert_pem = _sign_cert_self(ssl_cert, ssl_csr)
    if not cert_pem:
        return (b'', b'')

    #
    # Save cert, chain, fullchain
    #  - chain = cert (since self signed)
    #
    chain_pem = cert_pem
    fullchain_pem = chain_pem

    save_cert_pem(cert_pem, db_dir)
    save_chain_pem(chain_pem, db_dir)
    save_fullchain_pem(fullchain_pem, db_dir)

    return (cert_pem, chain_pem)
