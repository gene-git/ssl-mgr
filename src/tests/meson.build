#
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Gene C <arch@sapience.com>
#
# Tests (not installed) - run with:  meson test -C <builddir>
#
# pytest is started under "env -i" so the caller's environment
# (PYTEST_ADDOPTS, SSL_MGR_TOPDIR, XDG_*, color settings ...) cannot leak in.
# conftest.py then sets up the rest of a minimal environment.
#
pytest_ok = run_command(py, '-c', 'import pytest', check: false).returncode() == 0
env_prog = find_program('env', required: false)

if pytest_ok and env_prog.found()
  test_dir = meson.current_source_dir()
  test('pytest',
    env_prog,
    args: ['-i',
           'PATH=/usr/bin:/bin',
           'LANG=C.UTF-8',
           'PYTHONDONTWRITEBYTECODE=1',
           py.full_path(), '-m', 'pytest',
           '-c', test_dir / 'pytest.ini',
           '--rootdir', test_dir,
           '-q', test_dir],
    workdir: test_dir,
    timeout: 600,
    verbose: true,
  )
else
  warning('pytest or env not found - tests disabled')
endif
