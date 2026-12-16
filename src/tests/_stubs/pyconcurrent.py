"""Test-only stand-in for pyconcurrent.run_prog."""
import os
import shutil
import subprocess


def _fake_rsync(pargs):
    """ emulate local: rsync -a --delete --mkpath src/ dst/ (only if rsync is missing) """
    (src, dst) = (pargs[-2], pargs[-1])
    if ':' in dst:
        return (1, '', 'fake rsync: remote not supported')
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, symlinks=True)
    return (0, '', '')


def run_prog(pargs, input_str=None, test=False, verb=False):
    if test:
        return (0, '', '')
    if pargs and pargs[0] == '/usr/bin/rsync' and not os.path.exists('/usr/bin/rsync'):
        return _fake_rsync(pargs)
    res = subprocess.run(pargs, input=input_str, capture_output=True, text=True, check=False)
    return (res.returncode, res.stdout, res.stderr)
