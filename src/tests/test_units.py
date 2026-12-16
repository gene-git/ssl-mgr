"""
Unit tests for fixes in the 2026-12-15 review.
"""
# pylint: disable=import-outside-toplevel,missing-function-docstring
import os
import stat
from pathlib import Path

import pytest


# ---------------------------------------------------------------- renew target
def test_renew_target_short_lived_cert():
    from ssl_mgr.config.renew_func_from_dict import renew_func_from_dict
    from ssl_mgr.config.renew_target import renew_target
    target: list = []
    adj: list = []
    renew_func_from_dict({}, target, adj)
    (days, _adj) = renew_target(target, adj, 0.5)
    assert days == pytest.approx(0.375)          # between (0, .25) and (1, .5)
    (days, _adj) = renew_target(target, adj, 90)
    assert days == pytest.approx(30)


def test_renew_info_defaults_without_config():
    from ssl_mgr.config.renew_info import RenewInfo
    info = RenewInfo()
    info.from_dict({})
    (renew, _days, _size) = info.renew_decision(90, 29)
    assert renew
    (renew, _days, _size) = info.renew_decision(90, 31)
    assert not renew


# ---------------------------------------------------------------- svc_depends
def test_svc_depends_keeps_all_entries():
    from ssl_mgr.config import ConfServ
    serv = ConfServ()
    serv.from_dict({'svc_depends': [['example.com', ['mail-ec']], ['any', ['web-ec']]],
                    'restart_cmd': '/usr/bin/true'})
    assert [(d.domain, d.services) for d in serv.svc_depends] == \
        [('example.com', ['mail-ec']), ('any', ['web-ec'])]
    assert serv.restart_cmd == ['/usr/bin/true']


def test_check_depends_first_entry_counts():
    from ssl_mgr.config import ConfServ
    from ssl_mgr.groups import GroupChange, GroupChanges
    from ssl_mgr.app.server_restarts import check_depends
    serv = ConfServ()
    serv.from_dict({'svc_depends': [['example.com', ['mail-ec']], ['example.net', ['web-ec']]]})

    changes = GroupChanges()
    chg = GroupChange()
    chg.add_svc_name('mail-ec')
    changes.add_group_change('example.com', chg)
    changes.add_group_change('example.net', GroupChange())
    assert check_depends(changes, serv)


def test_group_changes_dns_domains_only_changed():
    from ssl_mgr.groups import GroupChange, GroupChanges
    changes = GroupChanges()
    chg = GroupChange()
    chg.set_tlsa_changed()
    changes.add_group_change('a.com', chg)
    changes.add_group_change('b.com', GroupChange())
    assert changes.dns_domains_changed == ['a.com']


# ---------------------------------------------------------------- config read
def test_bad_yaml_no_crash_no_move(tmp_path: Path):
    from ssl_mgr.utils import read_config_path
    conf_d = tmp_path / 'conf.d'
    conf_d.mkdir()
    bad = conf_d / 'ssl-mgr.yaml'
    bad.write_text('globals: [unclosed\n')
    assert read_config_path(bad) == {}
    assert bad.exists()
    assert not (tmp_path / 'conf.d.backup').exists()


def test_toml_converted_and_backed_up(tmp_path: Path):
    from ssl_mgr.utils import read_config_path, read_yaml_file
    svc_dir = tmp_path / 'conf.d' / 'example.com'
    svc_dir.mkdir(parents=True)
    toml = svc_dir / 'web'
    toml.write_text('name = "w"\ndane_tls = [[25, "tcp", 3, 1, 1, "MX"]]\n')
    data = read_config_path(toml, quiet=True)
    assert data['dane_tls'][0]['port'] == 25
    assert read_yaml_file(svc_dir / 'web.yaml')['name'] == 'w'
    assert (tmp_path / 'conf.d.backup' / 'example.com' / 'web').exists()
    assert not toml.exists()


def test_stray_file_not_toml_no_crash(tmp_path: Path):
    from ssl_mgr.utils import read_config_path
    conf_d = tmp_path / 'conf.d'
    conf_d.mkdir()
    junk = conf_d / 'notes'
    junk.write_text('this is not [toml\n')
    assert read_config_path(junk, quiet=True) == {}
    assert junk.exists()


def test_dict_to_opts_renew_info_exact_key():
    from ssl_mgr.config import SslOptsData
    from ssl_mgr.config.dict_to_opts import dict_to_opts
    opts = SslOptsData()
    dict_to_opts(opts, {'info': {'x': 1}, 'renew_info': {'target_90': 20.0}})
    (renew, _d, _a) = opts.renew_info.renew_decision(90, 25)
    assert not renew                          # target now 20 days


def test_deprecated_renew_expire_days_migrated(tmp_path: Path):
    from ssl_mgr.config import SslOptsData
    from ssl_mgr.config.conf_read import read_ssl_mgr_conf
    conf_d = tmp_path / 'conf.d'
    conf_d.mkdir()
    (conf_d / 'ssl-mgr.yaml').write_text(
        'globals:\n  renew_expire_days: 12\ngroups:\n  - domain: x.com\n    services: [a]\n    active: true\n')
    opts = SslOptsData()
    opts.conf_dir = str(conf_d)
    conf = read_ssl_mgr_conf(opts)
    assert conf['renew_info'] == {'target_90': 12.0}


# ---------------------------------------------------------------- service config
def test_service_unknown_section_no_crash():
    from ssl_mgr.config_service.service_conf_data import ServiceConfData
    from ssl_mgr.config_service.service_conf_read import _dict_to_ssl_svc
    from ssl_mgr.config import SslOptsData
    svc = ServiceConfData(SslOptsData(), 'example.com', 'web')    # type: ignore[arg-type]
    assert _dict_to_ssl_svc(svc, {'x509': {'CN': 'a'}, 'KeyOpts': {'ktype': 'ec', 'bits': 1}})
    assert svc.ca is None
    assert svc.keyopts.ktype == 'ec'


def test_ca_group_requires_ca_section():
    from ssl_mgr.config_service.service_conf_data import ServiceConfData
    from ssl_mgr.config_service.service_conf_check import check_svc
    from ssl_mgr.config import SslOptsData
    svc = ServiceConfData(SslOptsData(), 'ca', 'my-root')    # type: ignore[arg-type]
    svc.name = 'root'
    svc.x509.CN = 'root'
    svc.x509.O = 'o'
    svc.x509.C = 'US'
    assert not check_svc(svc)
    svc.ca = svc.CA()
    svc.ca.sign_end_days = 365
    assert check_svc(svc)
    svc.ca.digest = 'sha-385'
    assert not check_svc(svc)


# ---------------------------------------------------------------- crypto helpers
def test_hash_name_spellings():
    from cryptography.hazmat.primitives import hashes
    from ssl_mgr.crypto_hash import lookup_hash_algo, is_known_hash
    assert isinstance(lookup_hash_algo('sha3-224'), hashes.SHA3_224)
    assert isinstance(lookup_hash_algo('SHA-384'), hashes.SHA384)
    assert is_known_hash('sha512') and not is_known_hash('md5')


def test_pem_split_ignores_leading_text():
    from ssl_mgr.crypto_base import cert_split_pem_string
    pem = ('Bag Attributes\n    localKeyID: 01\n'
           '-----BEGIN CERTIFICATE-----\nAAAA\n-----END CERTIFICATE-----\n'
           'junk\n-----BEGIN PRIVATE KEY-----\nBBBB\n-----END PRIVATE KEY-----\n')
    items = cert_split_pem_string(pem)
    assert [label for (label, _) in items] == ['CERTIFICATE', 'PRIVATE KEY']
    assert 'junk' not in items[0][1]


def test_private_key_written_0600(tmp_path: Path):
    from ssl_mgr.crypto_base import save_privkey_pem, save_bundle
    old = os.umask(0o022)
    try:
        assert save_privkey_pem(b'KEY\n', str(tmp_path))
        assert save_bundle(b'KEY\n', b'CHAIN\n', str(tmp_path))
    finally:
        os.umask(old)
    for name in ('privkey.pem', 'bundle.pem'):
        assert stat.S_IMODE((tmp_path / name).stat().st_mode) == 0o600
    assert not list(tmp_path.glob('*.tmp'))


def test_gen_key_ec_bad_curve():
    from ssl_mgr.crypto_cert.keys import gen_key_ec
    assert gen_key_ec('secp384') == b''
    assert gen_key_ec('secp384r1').startswith(b'-----BEGIN PRIVATE KEY')


# ---------------------------------------------------------------- dns helpers
def test_serial_arithmetic():
    from ssl_mgr.dns_base.check_acme import serial_newer_or_same
    assert serial_newer_or_same(10, 10)
    assert serial_newer_or_same(11, 10)
    assert not serial_newer_or_same(9, 10)
    assert serial_newer_or_same(1, 0xFFFFFFFF)     # wrap around


def test_mx_same_priority_kept():
    from ssl_mgr.dns_base._dns_data import _mx_host_dict
    mx = _mx_host_dict(['10 a.example.com.', '10 b.example.com.', '20 c.example.com.'])
    assert sorted(mx.values()) == ['a.example.com.', 'b.example.com.', 'c.example.com.']


# ---------------------------------------------------------------- symlinks / names
def test_make_symlink_atomic_replace(tmp_path: Path):
    from ssl_mgr.utils import make_symlink
    link = tmp_path / 'next'
    assert make_symlink('db/a', link)
    assert make_symlink('db/b', link)
    assert os.readlink(link) == 'db/b'
    (tmp_path / 'file').write_text('x')
    assert not make_symlink('db/c', tmp_path / 'file')


def test_valid_names():
    from ssl_mgr.config.opts_check import valid_name
    assert valid_name('example.com') and valid_name('mail-ec')
    assert not valid_name('a b') and not valid_name('../x') and not valid_name('a;rm')


# ---------------------------------------------------------------- certinfo / certbot logs
def test_certinfo_sans_without_subject():
    import datetime as dt
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ec
    from ssl_mgr.crypto_base.certinfo_utils import cert_info
    key = ec.generate_private_key(ec.SECP256R1())
    now = dt.datetime.now(dt.timezone.utc)
    sans = x509.SubjectAlternativeName([x509.DNSName('example.com'), x509.DNSName('www.example.com')])
    cert = (x509.CertificateBuilder().subject_name(x509.Name([]))
            .issuer_name(x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, 'CA')]))
            .public_key(key.public_key()).serial_number(1)
            .not_valid_before(now).not_valid_after(now + dt.timedelta(days=6))
            .add_extension(sans, critical=True)
            .sign(key, hashes.SHA256()))
    info = cert_info(cert)
    assert info.subject_CN == ''
    assert info.sans == ['example.com', 'www.example.com']


def test_prune_certbot_logs(tmp_path: Path):
    from ssl_mgr.cbot.certbothook_data import prune_certbot_logs
    (tmp_path / 'letsencrypt.log').write_text('x')
    for num in (1, 2, 3, 20, 21, 999):
        (tmp_path / f'letsencrypt.log.{num}').write_text('x')
    (tmp_path / 'letsencrypt.log.bak').write_text('x')
    assert prune_certbot_logs(str(tmp_path), keep=20) == 2
    left = sorted(p.name for p in tmp_path.iterdir())
    assert left == ['letsencrypt.log', 'letsencrypt.log.1', 'letsencrypt.log.2', 'letsencrypt.log.20',
                    'letsencrypt.log.3', 'letsencrypt.log.bak']
