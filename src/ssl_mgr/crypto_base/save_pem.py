# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Cert helpers
"""
import stat
from pathlib import Path
from cryptography import x509
from cryptography.x509 import load_pem_x509_certificate
from ssl_mgr.utils import write_pem
from ssl_mgr.utils import read_pem
from ssl_mgr.utils import get_file_time_ns


# private keys (and anything containing them) : owner rw only
_KEY_FILE_MODE = stat.S_IRUSR | stat.S_IWUSR


def read_privkey_pem(db_dir: str) -> bytes:
    """ read privkey pem file and return the pem """
    pemfile = 'privkey.pem'
    privkey_pem = read_pem(db_dir, pemfile)
    return privkey_pem


def save_privkey_pem(privkey_pem: bytes, db_dir: str) -> bool:
    """
    Save privkey pem file into db_dir
    File is created with restrictive permissions (0600).
    """
    return write_pem(privkey_pem, db_dir, 'privkey.pem', mode=_KEY_FILE_MODE)


def save_chain_pem(chain_pem: bytes, db_dir: str) -> bool:
    """
    write out pem file into db_dir
    """
    okay = write_pem(chain_pem, db_dir, 'chain.pem')
    return okay


def save_fullchain_pem(fullchain_pem: bytes, db_dir: str) -> bool:
    """
    write out pem file into db_dir
    """
    okay = write_pem(fullchain_pem, db_dir, 'fullchain.pem')
    return okay


def save_cert_pem(cert_pem: bytes, db_dir: str) -> bool:
    """
    write out pem file into db_dir
    """
    okay = write_pem(cert_pem, db_dir, 'cert.pem')
    return okay


def read_fullchain_pem(db_dir: str) -> bytes:
    """
    Read fullchain
    """
    fullchain_pem = read_pem(db_dir, 'fullchain.pem')
    return fullchain_pem


def read_chain_pem(db_dir: str) -> bytes:
    """
    Read chain
    """
    chain_pem = read_pem(db_dir, 'chain.pem')
    return chain_pem


def read_cert_pem(db_dir: str) -> bytes:
    """
    Read cert
    """
    cert_pem = read_pem(db_dir, 'cert.pem')
    return cert_pem


def cert_file_time_ns(db_dir: str):
    """ return the cert file time in nanosecs"""
    path = Path(db_dir) / 'cert.pem'
    return get_file_time_ns(path)


def save_bundle(key_pem: bytes, fullchain_pem: bytes, db_dir: str) -> bool:
    """
    Save bundle = key + fullchain
    """
    bundle_pem = key_pem + fullchain_pem
    return write_pem(bundle_pem, db_dir, 'bundle.pem', mode=_KEY_FILE_MODE)


def read_cert(fpath: str) -> x509.Certificate | None:
    """
    Read pem file and return x509.Certificate
     - fpath = full path to certificate file
    """
    path = Path(fpath)
    certname = path.name
    dirname = str(path.parents[0])

    cert_pem = read_pem(dirname, certname)
    if not cert_pem:
        return None
    try:
        return load_pem_x509_certificate(cert_pem)
    except ValueError:
        return None
