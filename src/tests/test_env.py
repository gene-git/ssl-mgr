"""
The test session must run with a clean environment.
"""
# pylint: disable=missing-function-docstring
import os
import time


def test_environment_is_clean():
    for key in ('SSL_MGR_TOPDIR', 'CERTBOT_DOMAIN', 'NO_COLOR', 'FORCE_COLOR', 'COLUMNS', 'TERM'):
        assert key not in os.environ, key
    assert os.environ['TZ'] == 'UTC' and time.strftime('%Z') == 'UTC'
    assert os.environ['LANG'] == 'C.UTF-8'
    runtime = os.environ['XDG_RUNTIME_DIR']
    assert os.path.isdir(runtime) and (os.stat(runtime).st_mode & 0o777) == 0o700
