# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Shared types etc
"""
from typing import TypeIs

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.hazmat.primitives.asymmetric import ed448
from cryptography.hazmat.primitives.asymmetric import x25519
from cryptography.hazmat.primitives.asymmetric import x448
# from cryptography.hazmat.primitives.asymmetric import dh

from cryptography.hazmat.primitives.asymmetric import mldsa
from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes
from cryptography.hazmat.primitives.asymmetric.types import PublicKeyTypes
from cryptography.hazmat.primitives.asymmetric.types import CertificatePublicKeyTypes

#
# Note:
# sign() support is for KeyTypePrv
#
type AnyKey = PrivateKeyTypes | PublicKeyTypes | CertificatePublicKeyTypes

type KeyTypePrvOther = (
        x25519.X25519PrivateKey |
        x448.X448PrivateKey |
        mlkem.MLKEM768PrivateKey |
        mlkem.MLKEM1024PrivateKey
        )

type KeyTypePubOther = (
        x25519.X25519PublicKey |
        x448.X448PublicKey |
        mlkem.MLKEM768PublicKey |
        mlkem.MLKEM1024PublicKey
        )

type KeyTypePrv = (
        ed25519.Ed25519PrivateKey |
        ed448.Ed448PrivateKey |
        rsa.RSAPrivateKey |
        ec.EllipticCurvePrivateKey |
        mldsa.MLDSA44PrivateKey |
        mldsa.MLDSA65PrivateKey |
        mldsa.MLDSA87PrivateKey
        )

type KeyTypePub = (
        ed25519.Ed25519PublicKey |
        ed448.Ed448PublicKey |
        rsa.RSAPublicKey |
        ec.EllipticCurvePublicKey |
        mldsa.MLDSA44PublicKey |
        mldsa.MLDSA65PublicKey |
        mldsa.MLDSA87PublicKey
        )


def valid_prvkey_type(key: PrivateKeyTypes) -> TypeIs[KeyTypePrv]:
    """
    Returns true if private key type can be used to sign (certs, CSRs).

    cryptography module has some functions/classes accept many
    key types, but signing is restricted to these.
    (x25519 / x448 / ML-KEM are key agreement / KEM keys and cannot sign.)
    """
    return isinstance(key, (ed25519.Ed25519PrivateKey, ed448.Ed448PrivateKey,
                            rsa.RSAPrivateKey, ec.EllipticCurvePrivateKey,
                            mldsa.MLDSA44PrivateKey, mldsa.MLDSA65PrivateKey, mldsa.MLDSA87PrivateKey))


def sign_with_hash(key: PrivateKeyTypes) -> bool:
    """
    Need a hash:
        rsa.RSAPrivateKe
        ec.EllipticCurvePrivateKey
        dsa.DSAPrivateKey (deprecated)
    No hash
        ed25519.Ed25519PrivateKe
        ed448.Ed448PrivateKe
        mldsa.MLDSA44/65/87PrivateKe
    """
    return isinstance(key, (rsa.RSAPrivateKey, ec.EllipticCurvePrivateKey))


#
# Supported elliptic curves for EC keys.
# Explicit table (rather than getattr(ec, name)) so only sensible
# curves are accepted and type checkers / linters know these are classes.
#
_EC_CURVES: dict[str, type[ec.EllipticCurve]] = {
    'SECP256R1': ec.SECP256R1,
    'SECP384R1': ec.SECP384R1,
    'SECP521R1': ec.SECP521R1,
    'BRAINPOOLP256R1': ec.BrainpoolP256R1,
    'BRAINPOOLP384R1': ec.BrainpoolP384R1,
    'BRAINPOOLP512R1': ec.BrainpoolP512R1,
}

_EC_CURVE_ALIASES: dict[str, str] = {
    'PRIME256V1': 'SECP256R1',
    'P256': 'SECP256R1',
    'P384': 'SECP384R1',
    'P521': 'SECP521R1',
}


def ec_curve_lookup(curve_name: str) -> type[ec.EllipticCurve] | None:
    """
    Map curve name to its cryptography class (case insensitive).
    Accepts e.g. secp384r1, P-384, prime256v1.
    Returns None if not supported.
    """
    if not curve_name:
        return None
    name = curve_name.strip().upper().replace('-', '').replace('_', '')
    name = _EC_CURVE_ALIASES.get(name, name)
    return _EC_CURVES.get(name)


def ec_curve_names() -> list[str]:
    """ supported curve names (lower case) """
    return [name.lower() for name in _EC_CURVES]
