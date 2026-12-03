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
from cryptography.hazmat.primitives.asymmetric import dh

from cryptography.hazmat.primitives.asymmetric import mldsa
from cryptography.hazmat.primitives.asymmetric import mlkem
from cryptography.hazmat.primitives.asymmetric.types import PrivateKeyTypes
from cryptography.hazmat.primitives.asymmetric.types import PublicKeyTypes
from cryptography.hazmat.primitives.asymmetric.types import CertificatePublicKeyTypes

type AnyKey = PrivateKeyTypes | PublicKeyTypes | CertificatePublicKeyTypes

#
# Note:
# sign() supports these key types only:
#  Ed25519PrivateKey | Ed448PrivateKey | RSAPrivateKey
#  | DSAPrivateKey | EllipticCurvePrivateKey
#
type KeyTypePrvOther = (
        x25519.X25519PrivateKey |
        x448.X448PrivateKey |
        dh.DHPrivateKey |
        mldsa.MLDSA44PrivateKey |
        mldsa.MLDSA65PrivateKey |
        mldsa.MLDSA87PrivateKey |
        mlkem.MLKEM768PrivateKey |
        mlkem.MLKEM1024PrivateKey
        )

type KeyTypePrv = (
        ed25519.Ed25519PrivateKey |
        ed448.Ed448PrivateKey |
        rsa.RSAPrivateKey |
        ec.EllipticCurvePrivateKey
        )

type KeyTypePubOther = (
        x25519.X25519PublicKey |
        x448.X448PublicKey |
        dh.DHPublicKey |
        mldsa.MLDSA44PublicKey |
        mldsa.MLDSA65PublicKey |
        mldsa.MLDSA87PublicKey |
        mlkem.MLKEM768PublicKey |
        mlkem.MLKEM1024PublicKey
        )

type KeyTypePub = (
        ed25519.Ed25519PublicKey |
        ed448.Ed448PublicKey |
        rsa.RSAPublicKey |
        ec.EllipticCurvePublicKey
        )


def valid_prvkey_type(key: PrivateKeyTypes) -> TypeIs[KeyTypePrv]:
    """
    Returns true if private key type is acceptable.

    cryptography module has some functions/classes accept many
    key types, but others (like signing) are restricted.

    We only use the subset and this checks the key is usable.
    """
    return isinstance(key, (ed25519.Ed25519PrivateKey, ed448.Ed448PrivateKey,
                            rsa.RSAPrivateKey, ec.EllipticCurvePrivateKey))


def valid_pubkey_type(key: PublicKeyTypes) -> TypeIs[KeyTypePub]:
    """
    Returns true if private key type is acceptable.

    cryptography module has some functions/classes accept many
    key types, but others (like signing) are restricted.

    We only use the subset and this checks the key is usable.
    """
    return isinstance(key, (ed25519.Ed25519PublicKey, ed448.Ed448PublicKey,
                            rsa.RSAPublicKey, ec.EllipticCurvePublicKey))
