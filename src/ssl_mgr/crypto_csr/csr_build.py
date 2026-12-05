# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Tools - CSR
"""
# pylint: disable=too-many-locals
import ipaddress
from cryptography import x509
from cryptography.x509 import CertificateSigningRequestBuilder
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from cryptography.exceptions import UnsupportedAlgorithm

from ssl_mgr.crypto_base import valid_prvkey_type
from ssl_mgr.crypto_hash import lookup_hash_algo
from ssl_mgr.crypto_base import sign_with_hash
from ssl_mgr.utils import (is_valid_ip4, is_valid_ip6)

from .csr_data import (SslCsrData)


def _x509_name(svc_x509) -> x509.Name:
    """
    Fill x509.Name fields from svc_x509
    """
    subject = x509.Name([
            x509.NameAttribute(NameOID.COMMON_NAME, svc_x509.CN),
            x509.NameAttribute(NameOID.COUNTRY_NAME, svc_x509.C),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, svc_x509.ST),
            x509.NameAttribute(NameOID.LOCALITY_NAME, svc_x509.L),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, svc_x509.O),
            x509.NameAttribute(NameOID.ORGANIZATIONAL_UNIT_NAME, svc_x509.OU),
            x509.NameAttribute(NameOID.EMAIL_ADDRESS, svc_x509.email),
            ])
    return subject


def _alt_names_list(sans: list[str]) -> list[x509.GeneralName]:
    """
    Create the X509 alt names for CSR
    """
    alt_names: list[x509.GeneralName] = []
    for name in sans:
        if is_valid_ip4(name):
            ipv4 = ipaddress.IPv4Address(name)
            x509_ip = x509.IPAddress(ipv4)
            alt_names.append(x509_ip)

        elif is_valid_ip6(name):
            ipv6 = ipaddress.IPv6Address(name)
            x509_ip = x509.IPAddress(ipv6)
            alt_names.append(x509_ip)

        else:
            x509_dns_name = x509.DNSName(name)
            alt_names.append(x509_dns_name)

    return alt_names


def csr_generate(ssl_csr: SslCsrData, key_pem: bytes) -> tuple[x509.CertificateSigningRequest | None, bytes]:
    """
    Make a CSR
    Input:  ssl_csr, privkey
    Output: CSR
    """
    if not key_pem:
        print('Err: Generate CSR requires private key - skipped')
        return (None, b'')

    svc_x509 = ssl_csr.svc.x509

    if not svc_x509.CN:
        print('Err: CN must be set in ServiceConf.x509.CN')
        return (None, b'')

    #
    # priv and pub keys
    # Note that this can return more types than supported by sign()
    # - validate supported types ising valid_prvkey_type()
    #
    key = load_pem_private_key(key_pem, password=None)
    pub_key = key.public_key()

    #
    # Check the key is supported algo to sign()
    # - pub_key_pem = pub_key.public_bytes(encoding=Encoding.PEM, format=PublicFormat.SubjectPublicKeyInfo)
    #
    if not valid_prvkey_type(key):
        print('Err: Invalid private key type')
        return (None, b'')

    ssl_csr.key_pkey = key

    #
    # SANS: Subject Alternative Names
    #
    sans = svc_x509.sans
    if svc_x509.CN not in svc_x509.sans:
        sans = [svc_x509.CN] + svc_x509.sans

    #
    # handle both domain names and ipv4/ipv6 IP addresses
    #
    alt_names: list[x509.GeneralName] = _alt_names_list(sans)

    #
    # Extensions
    #
    if ssl_csr.is_ca:
        basic_constraints = x509.BasicConstraints(ca=True, path_length=None)
    else:
        basic_constraints = x509.BasicConstraints(ca=False, path_length=None)

    x509_sans = x509.SubjectAlternativeName(alt_names)

    kw_key_usage = {'digital_signature': True,
                    'key_encipherment': True,
                    'key_cert_sign': ssl_csr.is_ca,
                    'key_agreement': True,
                    'content_commitment': False,
                    'data_encipherment': False,
                    'crl_sign': ssl_csr.is_ca,
                    'encipher_only': False,
                    'decipher_only': False,
                    }
    key_usage = x509.KeyUsage(**kw_key_usage)

    extended_key_usage = x509.ExtendedKeyUsage(
            [x509.oid.ExtendedKeyUsageOID.SERVER_AUTH,
             x509.oid.ExtendedKeyUsageOID.CLIENT_AUTH,
             x509.oid.ExtendedKeyUsageOID.EMAIL_PROTECTION,
             x509.oid.ExtendedKeyUsageOID.CODE_SIGNING,
             x509.oid.ExtendedKeyUsageOID.TIME_STAMPING,
             ])

    #
    # key.public_key() returns type including DH types which are not valid
    # when calling for key_id as below 2 lines
    #
    subject_key_id = x509.SubjectKeyIdentifier.from_public_key(pub_key)  # type: ignore[arg-type]

    authority_key_id = x509.AuthorityKeyIdentifier.from_issuer_public_key(pub_key)  # type: ignore[arg-type]

    #
    # Set x509 Name info
    #
    subject = _x509_name(svc_x509)

    #
    # Build the CSR
    #
    csr_bld = CertificateSigningRequestBuilder(subject)

    csr_bld = csr_bld.add_extension(basic_constraints, critical=True)
    csr_bld = csr_bld.add_extension(key_usage, critical=False)
    csr_bld = csr_bld.add_extension(extended_key_usage, critical=False)
    csr_bld = csr_bld.add_extension(subject_key_id, critical=False)
    csr_bld = csr_bld.add_extension(authority_key_id, critical=False)
    csr_bld = csr_bld.add_extension(x509_sans, critical=False)

    #
    # lookup hash type (from hashes module) from name string
    #
    if sign_with_hash(key):
        hash_algo = lookup_hash_algo(ssl_csr.digest)
    else:
        hash_algo = None

    #
    # generate the csr
    # - check for supported key types
    #
    try:
        csr = csr_bld.sign(key, hash_algo)

    except TypeError as exc:
        print(f'Signing error with key type : {exc}')
        return (None, b'')

    except UnsupportedAlgorithm as exc:
        print(f'Signing error with hash algo : {exc}')
        return (None, b'')

    #
    # serialize to PEM
    #
    csr_pem = csr.public_bytes(encoding=serialization.Encoding.PEM)

    return (csr, csr_pem)
