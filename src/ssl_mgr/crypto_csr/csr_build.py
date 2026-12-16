# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Tools - CSR
"""
# pylint: disable=too-many-locals
import ipaddress
from cryptography import x509
from cryptography.x509 import CertificateSigningRequestBuilder
from cryptography.x509.oid import NameOID, ExtendedKeyUsageOID
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.exceptions import UnsupportedAlgorithm

from ssl_mgr.crypto_base import valid_prvkey_type
from ssl_mgr.crypto_base import KeyTypePrv
from ssl_mgr.crypto_hash import lookup_hash_algo
from ssl_mgr.crypto_base import sign_with_hash
from ssl_mgr.utils import Log

from .csr_data import (SslCsrData)


def _x509_name(svc_x509) -> x509.Name:
    """
    Fill x509.Name fields from svc_x509.
    Empty fields are omitted (empty RDNs are poor practice).
    """
    fields = (
        (NameOID.COMMON_NAME, svc_x509.CN),
        (NameOID.COUNTRY_NAME, svc_x509.C),
        (NameOID.STATE_OR_PROVINCE_NAME, svc_x509.ST),
        (NameOID.LOCALITY_NAME, svc_x509.L),
        (NameOID.ORGANIZATION_NAME, svc_x509.O),
        (NameOID.ORGANIZATIONAL_UNIT_NAME, svc_x509.OU),
        (NameOID.EMAIL_ADDRESS, svc_x509.email),
    )
    attrs = [x509.NameAttribute(oid, str(val)) for (oid, val) in fields if val]
    return x509.Name(attrs)


def _alt_names_list(sans: list[str]) -> list[x509.GeneralName]:
    """
    Create the X509 alt names for CSR.
    IP addresses (v4/v6) become IPAddress entries, anything else is a DNSName.
    """
    alt_names: list[x509.GeneralName] = []
    for name in sans:
        try:
            ip_addr = ipaddress.ip_address(name)
            alt_names.append(x509.IPAddress(ip_addr))
        except ValueError:
            alt_names.append(x509.DNSName(name))
    return alt_names


def _key_usage(key: KeyTypePrv, is_ca: bool) -> x509.KeyUsage:
    """
    Key usage appropriate for the key type.
     - CA: digitalSignature, keyCertSign, cRLSign
     - RSA leaf: digitalSignature, keyEncipherment
     - EC / EdDSA / ML-DSA leaf: digitalSignature only
       (ML-DSA is signature only; keyEncipherment does not apply to EC)
    """
    key_encipherment = (not is_ca) and isinstance(key, rsa.RSAPrivateKey)
    return x509.KeyUsage(digital_signature=True,
                         content_commitment=False,
                         key_encipherment=key_encipherment,
                         data_encipherment=False,
                         key_agreement=False,
                         key_cert_sign=is_ca,
                         crl_sign=is_ca,
                         encipher_only=False,
                         decipher_only=False)


def csr_generate(ssl_csr: SslCsrData, key_pem: bytes) -> tuple[x509.CertificateSigningRequest | None, bytes]:
    """
    Make a CSR
    Input:  ssl_csr, privkey
    Output: CSR

    Note: The AuthorityKeyIdentifier is NOT put in the CSR - it must identify
    the issuer's key and is added by the signer.
    """
    logs = Log.logs
    if not key_pem:
        logs('Err: Generate CSR requires private key - skipped\n')
        return (None, b'')

    svc_x509 = ssl_csr.svc.x509

    if not svc_x509.CN:
        logs('Err: CN must be set in ServiceConf.x509.CN\n')
        return (None, b'')

    #
    # priv and pub keys
    # Note that this can return more types than supported by sign()
    #
    key = load_pem_private_key(key_pem, password=None)
    if not valid_prvkey_type(key):
        logs('Err: Invalid private key type\n')
        return (None, b'')

    pub_key = key.public_key()
    ssl_csr.key_pkey = key

    #
    # SANS: Subject Alternative Names (CN always included)
    #
    sans = list(svc_x509.sans)
    if svc_x509.CN not in sans:
        sans = [svc_x509.CN] + sans

    alt_names: list[x509.GeneralName] = _alt_names_list(sans)

    #
    # Extensions
    #
    basic_constraints = x509.BasicConstraints(ca=ssl_csr.is_ca, path_length=None)
    key_usage = _key_usage(key, ssl_csr.is_ca)
    subject_key_id = x509.SubjectKeyIdentifier.from_public_key(pub_key)
    subject = _x509_name(svc_x509)

    csr_bld = CertificateSigningRequestBuilder(subject)
    csr_bld = csr_bld.add_extension(basic_constraints, critical=True)
    csr_bld = csr_bld.add_extension(key_usage, critical=True)
    csr_bld = csr_bld.add_extension(subject_key_id, critical=False)

    #
    # EKU only for end-entity certs. An EKU on a CA cert constrains the entire chain.
    #
    if not ssl_csr.is_ca:
        extended_key_usage = x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH,
                                                    ExtendedKeyUsageOID.CLIENT_AUTH])
        csr_bld = csr_bld.add_extension(extended_key_usage, critical=False)

    if alt_names:
        csr_bld = csr_bld.add_extension(x509.SubjectAlternativeName(alt_names), critical=False)

    #
    # hash (None for EdDSA / ML-DSA)
    #
    hash_algo = lookup_hash_algo(ssl_csr.digest) if sign_with_hash(key) else None

    try:
        csr = csr_bld.sign(key, hash_algo)
    except TypeError as exc:
        logs(f'Signing error with key type : {exc}\n')
        return (None, b'')
    except UnsupportedAlgorithm as exc:
        logs(f'Signing error with hash algo : {exc}\n')
        return (None, b'')

    csr_pem = csr.public_bytes(encoding=serialization.Encoding.PEM)
    return (csr, csr_pem)
