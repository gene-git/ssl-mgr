# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Certificate Hash
"""
import sys

from cryptography.hazmat.primitives import hashes
# from cryptography.hazmat.primitives.hashes import HashAlgorithm
# from cryptography.hazmat.primitives.hashes import HashContext
from cryptography.exceptions import UnsupportedAlgorithm

#
#
# sign only supports:
#       SHA224 | SHA256 | SHA384 | SHA512
#       | SHA3_224 | SHA3_256 | SHA3_384 | SHA3_512
# So we will only support these as well.
# So drop:
# SHAKE128 | SHAKE256 | MD5 | BLAKE2b | BLAKE2s SHA512_224 | SHA512_256
#
type HashAlgo = (
                 hashes.SHA224 |
                 hashes.SHA256 |
                 hashes.SHA384 |
                 hashes.SHA512 |
                 hashes.SHA3_224 |
                 hashes.SHA3_256 |
                 hashes.SHA3_384 |
                 hashes.SHA3_512
                 )


_HASHES: dict[str, type[HashAlgo]] = {
    'SHA224': hashes.SHA224,
    'SHA256': hashes.SHA256,
    'SHA384': hashes.SHA384,
    'SHA512': hashes.SHA512,
    'SHA3_224': hashes.SHA3_224,
    'SHA3_256': hashes.SHA3_256,
    'SHA3_384': hashes.SHA3_384,
    'SHA3_512': hashes.SHA3_512,
}


def normalize_hash_name(hash_name: str) -> str:
    """
    Accept common spellings: sha384, SHA-384, sha3-256, SHA3_256 ...
    """
    name = hash_name.strip().upper().replace('-', '_')
    if name.startswith('SHA_'):         # SHA-384 -> SHA384
        name = 'SHA' + name[4:]
    return name


def is_known_hash(hash_name: str) -> bool:
    """ True if hash name is supported """
    return bool(hash_name) and normalize_hash_name(hash_name) in _HASHES


def lookup_hash_algo(hash_name: str) -> HashAlgo:
    """
    hash type string mapped to hashes.xxx()
     e.g.
        sha384 => hashes.SHA384()
    Empty name => SHA256.
    Unknown name => SHA256 with a warning (use is_known_hash() to validate config).
    NB: SM3 is a CN govt hash and unsupported by hashlib or us
    """
    if not hash_name:
        return hashes.SHA256()

    algo = _HASHES.get(normalize_hash_name(hash_name))
    if algo is None:
        print(f'Warning: unknown hash "{hash_name}" - using SHA256', file=sys.stderr)
        return hashes.SHA256()
    return algo()


def make_hash(data: bytes, hash_algo: HashAlgo) -> bytes:
    """
    Make hash
    """
    try:
        digest = hashes.Hash(hash_algo)

    except UnsupportedAlgorithm:
        # should not happen
        digest = hashes.Hash(hashes.SHA256())

    digest.update(data)
    hashbytes = digest.finalize()
    return hashbytes
