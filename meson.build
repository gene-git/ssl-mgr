#
# SPDX-License-Identifier: GPL-2.0-or-later
# Copyright (c) 2026 Gene C <arch@sapience.com>
#
project('ssl-mgr',
  version: files('src/version.txt'),
  meson_version: '>=1.10.0',
  default_options: [
    'prefix=/usr',
    'mandir=share/man',
    ],
)

d_etc = get_option('sysconfdir')
d_lib = get_option('libdir')
d_bin = get_option('bindir')
d_man = get_option('mandir')
d_share = get_option('datadir')

#
# Pure python package - no C toolchain required
#
py_mod = import('python')
py = py_mod.find_installation(pure: true)
src_root = meson.project_source_root()

#
# top-level files
#

#
# Python submodules
#
subdir('src/ssl_mgr')

#
# Tests (not installed)
#
subdir('src/tests')

#
# Deps
#

#
# Executables
#
configure_file(
  input: 'src/ssl_mgr/apps/sslm-mgr.py',
  output: 'sslm-mgr',
  copy: true,
  install_dir: d_bin,
  install_mode: 'rwxr-xr-x'
)
configure_file(
  input: 'src/ssl_mgr/apps/sslm-info.py',
  output: 'sslm-info',
  copy: true,
  install_dir: d_bin,
  install_mode: 'rwxr-xr-x'
)
configure_file(
  input: 'src/ssl_mgr/apps/sslm-verify.py',
  output: 'sslm-verify',
  copy: true,
  install_dir: d_bin,
  install_mode: 'rwxr-xr-x'
)
configure_file(
  input: 'src/ssl_mgr/apps/sslm-tlsa-hash.py',
  output: 'sslm-tlsa-hash',
  copy: true,
  install_dir: d_bin,
  install_mode: 'rwxr-xr-x'
)

configure_file(
  input: 'src/ssl_mgr/libexec/sslm-auth-hook.py',
  output: 'sslm-auth-hook',
  copy: true,
  install_dir: d_lib / 'ssl-mgr',
  install_mode: 'rwxr-xr-x'
)


#
# Install
#
s_etc = 'src/data/etc'
s_scripts = './scripts'
s_license = 'src/data/license'
s_changelog = 'src/data/changelog'
s_docs = 'src/data/docs'
manual = 'ssl-mgr.pdf'

# 
# /etc/ssl-mgr
# 

install_subdir(
  [
    s_etc / 'examples',
  ],
  install_dir: d_etc / 'ssl-mgr',
  strip_directory: false
)


# 
# /usr/share/ssl-mgr/docs
# 
# Docs are prebuilt (src/data/docs/build-manual.sh) - install if present
fs = import('fs')
if fs.is_file(s_docs / manual)
  install_data(
    [
      s_docs / manual,
    ],
    install_dir: d_share / 'ssl-mgr/docs'
  )
else
  warning('Manual ' + s_docs / manual + ' not built - skipped')
endif

if fs.is_dir(s_docs / 'html')
  install_subdir(
    [
      s_docs / 'html',
    ],
    install_dir: d_share / 'ssl-mgr/docs',
    strip_directory: false
  )
else
  warning('HTML docs not built - skipped')
endif

# 
# /usr/share/ssl-mgr 
# 
install_data(
  [
    'README.rst',
    'Changes-recent.rst',
    s_changelog / 'Changelog.rst',
    'packaging/PKGBUILD',
    'packaging/.nvchecker.toml',
    'packaging/Changelog',
  ],
  install_dir: d_share / 'ssl-mgr'
)

# 
# /usr/share/licenses/ssl-mgr 
# 
install_data(
  [
    s_license / 'License-gpl-2.0.txt',
    s_license / 'License.rst',
  ],
  install_dir: d_share / 'licenses/ssl-mgr'
)


