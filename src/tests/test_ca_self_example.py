"""
End-to-end: run the examples/ca-self flow (root + intermediate CAs and
certs signed by them, EC and ML-DSA) using the real sslm-mgr app, then
verify the resulting chains.
"""
# pylint: disable=missing-function-docstring
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from cryptography import x509

from conftest import TOP, app_env

APP = TOP / 'src' / 'ssl_mgr' / 'apps' / 'sslm-mgr.py'
EXAMPLE = TOP / 'src' / 'data' / 'etc' / 'examples' / 'ca-self'


def _run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    res = subprocess.run([sys.executable, str(APP), '--style', 'ascii', *args],
                         cwd=cwd, env=app_env(), capture_output=True, text=True, check=False)
    print(res.stdout, res.stderr)
    return res


@pytest.fixture(scope='module')
def built(tmp_path_factory) -> Path:
    work = tmp_path_factory.mktemp('ca-self')
    shutil.copytree(EXAMPLE / 'conf.d', work / 'conf.d')
    for svc in ('my-root', 'my-root-mldsa', 'my-int', 'my-int-mldsa'):
        for task in ('-renew', '-roll'):
            res = _run(work, task, f'ca:{svc}')
            assert res.returncode == 0
            assert 'Failed to perform' not in res.stdout, res.stdout
    for task in ('-renew', '-roll'):
        res = _run(work, task)
        assert 'Failed to perform' not in res.stdout, res.stdout
    return work


def _curr(work: Path, grp: str, svc: str) -> Path:
    return work / 'certs' / grp / svc / 'curr'


def test_files_and_perms(built: Path):
    for (grp, svc) in (('ca', 'my-root'), ('ca', 'my-int'), ('example.com', 'web-self'),
                       ('example.com', 'web-mldsa-self')):
        cdir = _curr(built, grp, svc)
        for name in ('privkey.pem', 'csr.pem', 'cert.pem', 'chain.pem', 'fullchain.pem', 'bundle.pem', 'info'):
            assert (cdir / name).is_file(), cdir / name
        for name in ('privkey.pem', 'bundle.pem'):
            assert stat.S_IMODE((cdir / name).stat().st_mode) == 0o600
        assert f'{svc} rolled to curr' in (cdir / 'info').read_text()


def test_openssl_verifies_ec_chain(built: Path):
    root = _curr(built, 'ca', 'my-root') / 'cert.pem'
    inter = _curr(built, 'ca', 'my-int') / 'cert.pem'
    leaf = _curr(built, 'example.com', 'web-self') / 'cert.pem'
    res = subprocess.run(['openssl', 'verify', '-CAfile', str(root), '-untrusted', str(inter), str(leaf)],
                         capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stdout + res.stderr


def _load(path: Path) -> x509.Certificate:
    return x509.load_pem_x509_certificate(path.read_bytes())


@pytest.mark.parametrize('root,inter,leaf', [('my-root', 'my-int', 'web-self'),
                                             ('my-root-mldsa', 'my-int-mldsa', 'web-mldsa-self')])
def test_chain_extensions(built: Path, root: str, inter: str, leaf: str):
    c_root = _load(_curr(built, 'ca', root) / 'cert.pem')
    c_int = _load(_curr(built, 'ca', inter) / 'cert.pem')
    c_leaf = _load(_curr(built, 'example.com', leaf) / 'cert.pem')

    def aki(cert):
        return cert.extensions.get_extension_for_class(x509.AuthorityKeyIdentifier).value.key_identifier

    def ski(cert):
        return cert.extensions.get_extension_for_class(x509.SubjectKeyIdentifier).value.digest

    assert aki(c_leaf) == ski(c_int)
    assert aki(c_int) == ski(c_root)
    assert aki(c_root) == ski(c_root)

    c_leaf.verify_directly_issued_by(c_int)
    c_int.verify_directly_issued_by(c_root)

    ku = c_leaf.extensions.get_extension_for_class(x509.KeyUsage).value
    assert ku.digital_signature and not ku.key_encipherment and not ku.key_agreement
    ku_int = c_int.extensions.get_extension_for_class(x509.KeyUsage).value
    assert ku_int.key_cert_sign and ku_int.crl_sign
    with pytest.raises(x509.ExtensionNotFound):
        c_int.extensions.get_extension_for_class(x509.ExtendedKeyUsage)

    # leaf never outlives its issuer
    assert c_leaf.not_valid_after_utc <= c_int.not_valid_after_utc
    # no empty subject attributes
    assert all(attr.value for attr in c_leaf.subject)


def test_status_run_changes_nothing(built: Path):
    prod = built / 'etc' / 'prod-certs'
    before = sorted((p, p.stat().st_mtime_ns) for p in prod.rglob('*') if p.is_file())
    res = _run(built, '-s')
    assert res.returncode == 0
    after = sorted((p, p.stat().st_mtime_ns) for p in prod.rglob('*') if p.is_file())
    assert before == after


def test_clean_all_keeps_linked(built: Path):
    res = _run(built, '--clean-all', '--clean-keep', '1', '-s')
    assert res.returncode == 0
    cdir = _curr(built, 'example.com', 'web-self')
    assert (cdir / 'cert.pem').is_file()
