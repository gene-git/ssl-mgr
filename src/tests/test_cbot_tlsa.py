"""
HTTP-01 token routing, TLSA record generation and example configs.
"""
# pylint: disable=missing-function-docstring,import-outside-toplevel
from pathlib import Path
from types import SimpleNamespace

from conftest import TOP


def _fake_certbot(servers: list[str], debug: bool = False):
    web = SimpleNamespace(servers=servers, server_dir='/srv')
    return SimpleNamespace(opts=SimpleNamespace(web=web, debug=debug), this_host='me',
                           this_fqdn='me.example.com', uid=1000, debug=debug)


def test_http_token_local_written_remote_scp(tmp_path: Path, monkeypatch):
    from ssl_mgr.cbot import auth_push_http as aph
    calls: list[list[str]] = []
    monkeypatch.setattr(aph, 'run_prog', lambda pargs, **kw: (calls.append(pargs), (0, '', ''))[1])
    monkeypatch.setattr(aph, '_fix_file_permission', lambda cb, path: None)

    token_path = tmp_path / 'tok'
    aph._token_to_webservers(_fake_certbot(['me', 'web2']), str(token_path), 'VAL')  # pylint: disable=protected-access

    assert token_path.read_text() == 'VAL\n'                 # local server: written locally
    assert len(calls) == 1 and calls[0][0] == '/usr/bin/scp'  # remote server: scp
    assert calls[0][-1] == f'web2:{token_path}'


def test_http_token_cleanup(tmp_path: Path, monkeypatch):
    from ssl_mgr.cbot import cleanup_http as ch
    calls: list[list[str]] = []
    monkeypatch.setattr(ch, 'run_prog', lambda pargs, **kw: (calls.append(pargs), (0, '', ''))[1])
    token_path = tmp_path / 'tok'
    token_path.write_text('x')
    ch._remove_web_server_token(_fake_certbot(['me.example.com', 'web2']), str(token_path))  # pylint: disable=protected-access
    assert not token_path.exists()
    assert calls == [['/usr/bin/ssh', 'web2', f'/usr/bin/rm -f {token_path}']]


def test_tlsa_records_no_duplicates():
    from ssl_mgr.tlsa.generate_file import _tlsa_update_one  # pylint: disable=protected-access
    from ssl_mgr.config_service import DaneTls
    d25 = DaneTls()
    d25.from_list([25, 'tcp', 3, 1, 1])
    d443 = DaneTls()
    d443.from_list([443, 'tcp', 3, 1, 1])
    sans = ['Example.com', 'www.example.com', '*.example.com', '10.0.0.1']
    svc = SimpleNamespace(dane_tls=[d25, d443], x509=SimpleNamespace(sans=sans))
    cert = SimpleNamespace(svc=svc, get_pubkey_hash=lambda h, serialize_fmt: 'ab' * 32,
                           get_cert_hash=lambda h: 'cd' * 32)
    ssl_dns = SimpleNamespace(apex_domain='example.com',
                              mx_hosts={'10': 'mx1.example.com.', '10.1': 'mx2.example.com.'})
    item = SimpleNamespace(ssl_dns=ssl_dns, dane_tls_ttl=0)
    owners = [rr.split()[0] for rr in _tlsa_update_one(cert, item)]   # type: ignore[arg-type]
    assert owners == ['_25._tcp.example.com.', '_25._tcp.mx1.example.com.', '_25._tcp.mx2.example.com.',
                      '_443._tcp.example.com.', '_443._tcp.www.example.com.']


def test_domain_tlsa_rewritten_when_dane_removed(tmp_path: Path):
    from ssl_mgr.groups.tlsa_update_domain import tlsa_update_domain
    work = tmp_path / 'certs' / 'example.com'
    (work / 'mail' / 'curr').mkdir(parents=True)
    rr = work / 'mail' / 'curr' / 'tlsa.rr'
    rr.write_text('_25._tcp.example.com. IN TLSA 3 1 1 abcd\n')
    opts = SimpleNamespace(roll=False, grps_svcs={'example.com': ['mail']},
                           conf_grps_svcs={'example.com': ['mail']})
    group = SimpleNamespace(opts=opts, grp_name='example.com', svcs=['mail'],
                            tlsa_path=str(work / 'tlsa.example.com'), work_dir=str(work))
    assert tlsa_update_domain(group)                                     # type: ignore[arg-type]
    assert 'TLSA 3 1 1 abcd' in (work / 'tlsa.example.com').read_text()

    rr.unlink()                                                          # dane removed
    assert tlsa_update_domain(group)                                     # type: ignore[arg-type]
    rows = [r for r in (work / 'tlsa.example.com').read_text().splitlines() if r and not r.startswith(';')]
    assert rows == []


def test_example_configs_parse_and_known_keys():
    from ssl_mgr.utils import read_yaml_file
    from ssl_mgr.config import SslOptsData
    from ssl_mgr.config_service.service_conf_data import ServiceConfData
    examples = TOP / 'src' / 'data' / 'etc' / 'examples'
    opts = SslOptsData()
    for path in examples.rglob('conf.d/**/*'):
        if not path.is_file():
            continue
        assert path.suffix == '.yaml', f'{path} should be .yaml'
        data = read_yaml_file(path)
        assert data, path
        if path.name == 'ssl-mgr.yaml':
            for key in data.get('globals', {}):
                assert hasattr(opts, key), f'{path}: unknown global {key}'
        elif path.name != 'ca-info.yaml':
            svc = ServiceConfData(opts, data['group'], data['service'])      # type: ignore[arg-type]
            assert data['group'] == path.parent.name and data['service'] == path.stem
            for key in data:
                assert key in ('X509', 'KeyOpts', 'CA') or hasattr(svc, key), f'{path}: {key}'
            for key in data.get('KeyOpts', {}):
                assert hasattr(svc.keyopts, key), f'{path}: KeyOpts {key}'
