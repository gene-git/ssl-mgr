"""
Test setup.
 - src/ is put on sys.path
 - src/tests/_stubs is appended (last) so it is only used for third party
   modules that are not installed (real packages always win).
 - Every test session runs with a clean, minimal environment (see clean_env).
   meson additionally starts pytest under "env -i" so nothing from the
   caller's shell (e.g. PYTEST_ADDOPTS) can leak in.
"""
import os
import sys
import time
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
SRC = TESTS.parent
TOP = SRC.parent
STUBS = TESTS / '_stubs'

sys.path.insert(0, str(SRC))
sys.path.append(str(STUBS))

#
# Variables kept from the caller. Everything else is removed.
#  - PATH: needed to find openssl etc
#  - PYTEST_*: pytest sets PYTEST_CURRENT_TEST itself during runs
#
_KEEP = ('PATH',)
_KEEP_PREFIX = ('PYTEST_',)


def _base_env(home: Path, runtime_dir: Path) -> dict[str, str]:
    """
    Minimal, predictable environment.
     - HOME / XDG_RUNTIME_DIR point to private temp dirs
       (lock files go in XDG_RUNTIME_DIR for non-root)
     - UTF-8 locale, UTC time zone
     - no SSL_MGR_TOPDIR, CERTBOT_*, color or terminal settings
    """
    env = {key: val for (key, val) in os.environ.items()
           if key in _KEEP or key.startswith(_KEEP_PREFIX)}
    env.setdefault('PATH', '/usr/bin:/bin')
    env.update({
        'HOME': str(home),
        'XDG_RUNTIME_DIR': str(runtime_dir),
        'LANG': 'C.UTF-8',
        'LC_ALL': 'C.UTF-8',
        'TZ': 'UTC',
        'PYTHONDONTWRITEBYTECODE': '1',
        'PYTHONHASHSEED': '0',
    })
    return env


@pytest.fixture(scope='session', autouse=True)
def clean_env(tmp_path_factory):
    """
    Replace os.environ with a clean one for the whole session
    (restored afterwards).
    """
    home = tmp_path_factory.mktemp('home')
    runtime_dir = tmp_path_factory.mktemp('run')
    runtime_dir.chmod(0o700)

    with pytest.MonkeyPatch.context() as mp:
        for key in list(os.environ):
            mp.delenv(key)
        for (key, val) in _base_env(home, runtime_dir).items():
            mp.setenv(key, val)
        time.tzset()
        yield
    time.tzset()


def app_env() -> dict[str, str]:
    """
    environment for running the apps in a subprocess:
    the (clean) session environment + PYTHONPATH for src and stubs.
    """
    env = dict(os.environ)
    env['PYTHONPATH'] = os.pathsep.join([str(SRC), str(STUBS)])
    return env
