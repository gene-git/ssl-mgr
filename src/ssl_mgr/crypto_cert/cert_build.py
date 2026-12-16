# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Build and sign an X.509 certificate from a CSR.
Shared by self-signed (root) and local CA signing.
"""
# pylint: disable=too-many-arguments, too-many-positional-arguments
from datetime import datetime, timezone, timedelta

from cryptography import x509
from cryptography.exceptions import UnsupportedAlgorithm
from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes

from ssl_mgr.crypto_base import valid_prvkey_type
from ssl_mgr.crypto_base import sign_with_hash
from ssl_mgr.crypto_hash import lookup_hash_algo
from ssl_mgr.utils import Log

#
# Allow for modest clock skew on clients
#
_BACKDATE = timedelta(minutes=5)


def build_signed_cert(csr: x509.CertificateSigningRequest,
                      issuer_name: x509.Name,
                      issuer_key: PrivateKeyTypes,
                      days: int,
                      digest: str = 'sha384',
                      issuer_not_after: datetime | None = None,
                      ) -> x509.Certificate | None:
    """
    Make certificate from csr signed by issuer_key.

    - Extensions are copied from the CSR, except any AuthorityKeyIdentifier,
      which is always derived from the issuer's public key.
    - Validity starts slightly in the past to allow for clock skew and is
      clamped so that it never outlives the issuing CA (issuer_not_after).

    Returns the certificate or None on error.
    """
    logs = Log.logs

    if not valid_prvkey_type(issuer_key):
        logs('Error: signing key type is unsupported\n')
        return None

    hash_algo = lookup_hash_algo(digest) if sign_with_hash(issuer_key) else None

    now = datetime.now(timezone.utc)
    time_start = now - _BACKDATE
    time_end = now + timedelta(days=max(1, days))
    if issuer_not_after and time_end > issuer_not_after:
        logs('  Note: cert validity clamped to issuing CA expiration\n')
        time_end = issuer_not_after

    bld = x509.CertificateBuilder()
    bld = bld.issuer_name(issuer_name)
    bld = bld.subject_name(csr.subject)
    bld = bld.public_key(csr.public_key())
    bld = bld.serial_number(x509.random_serial_number())
    bld = bld.not_valid_before(time_start)
    bld = bld.not_valid_after(time_end)

    for extension in csr.extensions:
        if isinstance(extension.value, x509.AuthorityKeyIdentifier):
            continue
        bld = bld.add_extension(extension.value, extension.critical)

    aki = x509.AuthorityKeyIdentifier.from_issuer_public_key(issuer_key.public_key())
    bld = bld.add_extension(aki, critical=False)

    try:
        return bld.sign(issuer_key, hash_algo)

    except TypeError as exc:
        logs(f'Signing error with key type : {exc}\n')

    except UnsupportedAlgorithm as exc:
        logs(f'Signing error with hash algo : {exc}\n')

    return None
