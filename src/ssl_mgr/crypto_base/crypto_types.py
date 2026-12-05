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
    Returns true if private key type is acceptable.

    cryptography module has some functions/classes accept many
    key types, but others (like signing) are restricted.

    We only use the subset and this checks the key is usable.
    """
    return isinstance(key, (ed25519.Ed25519PrivateKey, ed448.Ed448PrivateKey,
                            rsa.RSAPrivateKey, ec.EllipticCurvePrivateKey,
                            mldsa.MLDSA44PrivateKey, mldsa.MLDSA65PrivateKey, mldsa.MLDSA87PrivateKey,
                            x25519.X25519PrivateKey, x448.X448PrivateKey,
                            mlkem.MLKEM768PrivateKey, mlkem.MLKEM1024PrivateKey))


def valid_pubkey_type(key: PublicKeyTypes) -> TypeIs[KeyTypePub]:
    """
    Returns true if private key type is acceptable.

    cryptography module has some functions/classes accept many
    key types, but others (like signing) are restricted.

    We only use the subset and this checks the key is usable.
    """
    return isinstance(key, (ed25519.Ed25519PublicKey, ed448.Ed448PublicKey,
                            rsa.RSAPublicKey, ec.EllipticCurvePublicKey,
                            mldsa.MLDSA44PublicKey, mldsa.MLDSA65PublicKey, mldsa.MLDSA87PublicKey,
                            x25519.X25519PublicKey, x448.X448PublicKey,
                            mlkem.MLKEM768PublicKey, mlkem.MLKEM1024PublicKey))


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
