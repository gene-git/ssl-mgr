#!/usr/bin/python
# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Crypto primative - keys
"""
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric import mldsa

from cryptography.hazmat.primitives.serialization import Encoding
from cryptography.hazmat.primitives.serialization import NoEncryption
from cryptography.hazmat.primitives.serialization import PrivateFormat
from cryptography.hazmat.primitives.serialization import PublicFormat
from cryptography.hazmat.primitives.serialization import load_pem_private_key

from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes

from cryptography.exceptions import UnsupportedAlgorithm
from ssl_mgr.utils import Log
from ssl_mgr.crypto_base import (ec_curve_lookup, ec_curve_names)


def gen_key_rsa(bits: int = 2048) -> bytes:
    """
    Generate PEM encoded RSA key.

    :param int bits: Number of bits. At least 2048.
    :returns: new RSA key in PEM form with specified number of bits
    :rtype: str
    """
    if bits < 2048:
        Log.logs(f'RSA key length : {bits} must be >= 2048\n')
        return b''

    expon = 65537
    try:
        key = rsa.generate_private_key(public_exponent=expon, key_size=bits)
    except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
        txt = f'expon={expon} bits={bits} : {exc}'
        Log.logs(f'Failed to generate RSA key : {txt}\n')
        return b''

    key_pem = key.private_bytes(encoding=Encoding.PEM,
                                format=PrivateFormat.PKCS8,
                                encryption_algorithm=NoEncryption())
    return key_pem


def gen_key_ec(elliptic_curve: str = '') -> bytes:
    """
    Generate PEM encoded EC key.
    :param str elliptic_curve: The elliptic curve to use.

    :returns: new ECDSA key in PEM format (empty if curve unsupported)
    :rtype: bytes
    """
    curve = ec_curve_lookup(elliptic_curve)
    if curve is None:
        Log.logs(f'Invalid elliptic curve : {elliptic_curve} (supported: {", ".join(ec_curve_names())})\n')
        return b''

    try:
        key = ec.generate_private_key(curve=curve())

    except TypeError as exc:
        txt = f'{elliptic_curve} : {exc}'
        Log.logs(f'Unsupported elliptic curve: {txt}\n')
        return b''

    except UnsupportedAlgorithm as exc:
        Log.logs(f'Unsupported Algo : {exc}\n')
        return b''

    key_pem = key.private_bytes(encoding=Encoding.PEM,
                                format=PrivateFormat.PKCS8,
                                encryption_algorithm=NoEncryption())
    return key_pem


def gen_key_ml_dsa(algo: str = '') -> bytes:
    """
    Generate PEM encoded ml-dsa key.
    :param str ml_dsa_algo: 'ml-dsa-44', 'ml-dsa-65', 'ml-dsa-87'
    :returns: new ml-dsa key in PEM format
    """
    key: PrivateKeyTypes
    match algo:
        case 'ml-dsa-44':
            key = mldsa.MLDSA44PrivateKey.generate()

        case 'ml-dsa-65':
            key = mldsa.MLDSA65PrivateKey.generate()

        case 'ml-dsa-87':
            key = mldsa.MLDSA87PrivateKey.generate()

        case _:
            Log.logs(f'Unsupported ml-dsa algo: {algo}\n')
            return b''

    try:
        key_pem = key.private_bytes(encoding=Encoding.PEM, format=PrivateFormat.PKCS8,
                                    encryption_algorithm=NoEncryption())

    except (TypeError, UnsupportedAlgorithm) as exc:
        txt = f'{algo} : {exc}'
        Log.logs(f'Unsupported ml-dsa : {txt}\n')
        return b''

    return key_pem


def priv_to_pub_key(key_pem: bytes) -> bytes:
    """
    Returns public key associated with private key
    """
    try:
        key = load_pem_private_key(key_pem, password=None)
    except (ValueError, TypeError, UnsupportedAlgorithm) as exc:
        Log.logs(f'Failed to load private key PEM data : {exc}\n')
        return b''

    pubkey = key.public_key()
    pubkey_pem = pubkey.public_bytes(encoding=Encoding.PEM,
                                     format=PublicFormat.SubjectPublicKeyInfo)

    # _pkey = crypto.load_privatekey(file_type, key_pem, _passphrase)
    # _key_pem = crypto.dump_publickey(crypto.FILETYPE_PEM, _pkey)

    return pubkey_pem
