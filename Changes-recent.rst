Recent Updates
==============

**9.2.0**

* Fix: status now shows the first SAN when there is no subject CN
* Fix: Limit certbot logs kept in *<logdir>/letsencrypt*
       New global config *certbot_log_keep* (default 20) passed as 
       certbot option ``--max-log-backups``.
       Logs above the limit, including left overs from certbot default of 1000,
       are removed after each certbot run.
* Clean: Remove one unused file.

**9.1.0**

* Fix: Sans not displayed for newer certs without X509 Subject
* Improve --status output formatt of list of SANs

**9.0.2**

* Code review, code improvements and bug fixes

  - Drop AKI from CSR
  - Fix: Local CA: AKI from issuer public key.
  - Improve KeyUsage elements.
  - Fix: Empty X509 attributes skipped 
  - Fix: Leaf not_valid_after now clamped to issuing CAs not_valid_after
  - Fix: Bug with http-01 with local/remote mixed up.
  - Fix: Bug with some internal state change tracking.
  - Fix: With random renew option, random was inadvertently drawn twice.
  - Fix: Clean-all broken
  - Fix: Stale TLSA file when DANE is removed
  - Fix: Avoid possible duplicate apex domain record in TLSA file.
  - Fix: Handle hash name variations (e.g. SHA3_224 vs SHA3-224)
  - Fix: More secure file locks protecting against multiple runs at same time.
  - Fix: Improved handling of IP addresses used in SANs
  - Improve: input checks
  - Fix: Mixed case bug fixed by using lower case for all DNS.
  - Fix: Change certbot hook error exit to ensure certbot exits on hook errors.
  - Fix: Handle cert expirations < 1 day.
  - Fix: Option --dns-refresh 
  - Fix: Eliminate short race setting restrictive file permissions (private keys for example) 
  - Fix: Option --status could trigger a copy to production.
  - Fix: Dev option could create an empty "next" directory
  - Fix: Remove unused code.
  - Improve: File related tools.
  - Improve: Fine tune output format.

* Assisted-by: Claude (Anthropic) <https://claude.ai>

* Add test suite (thank you Claude)

* Migrate config file format to yaml.

  Please update all config files to new format by running::

        sslm-mgr --config-update
  
  which moves the previous (toml) files to conf.d.backup.
  if the new version is run before doing this,
  then active configs are automatically converted as they are loaded.
  However, we do recommend running this first: *--config-update*
  
  Note that comments are lost in the auto conversion process but they remain 
  in the backed up original files.

  We explored retaining comments but the converter code is a lot simpler and more robust
  without doing that. The format of DANE TLSA has been improved.


**8.6.0**

* Fix html output 
  Long lines were wrapped at 80 columns.

**8.5.0**

* Better output 
  
  - New --style <value> option : unicode, ascii.color, ascii and html

  By default uses unicode when stdout is a tty, otherwise ascii.

  If using cron that sends email (cronie or fcrontab) you can now have that
  use html. For example, this crontab file using::

    CONTENT_TYPE="text/html; charset=utf-8"
    30 14 * * * root /usr/bin/sslm-mgr --style html -renew
    30 17 * * * root /usr/bin/sslm-mgr --style html -roll

  will have the cron email use html and have a similar appearance to 
  manual runs in a terminal.

  - New dependency python-rich
  - Note that while this touches a lot of files most are trivial changes to output loggin/messaging

**8.4.0**

* PQC : Add support for ML-DSA keys

  - N.B. These are not yet supported by letsencrypt 
  - They can be used internally where self signed certs are acceptable. 

  See the manual section *Post Quantum Cryptography* for more information and examples.

**8.3.0 : No More Diffie-Hellman**

* sslm-dhparm has been removed as it is no longer needed.
  
  - Finite Field Diffie Hellman (which replaced earlier DH) as is now also deprecated.
  - See `RFC 10015 <https://www.rfc-editor.org/info/rfc10015/>`_
  
  Please remove any legacy DH parms from servers. E.G. Drop *ssl_dhparam* from nginx configs.

**8.2.0**

* Drop support for legacy DSA. New versions of cryptography are deprecating it.
  This was only being used to parse legacy certs.

  Fixes this warning from the cryptography module:
  /usr/lib/python3.14/site-packages/ssl_mgr/crypto_base/crypto_types.py:78: 
  CryptographyDeprecationWarning: DSA is deprecated and support will be removed in a future release. 
  Use a more modern signature algorithm.

**older**

* Update to lockmgr 2.1.0 API
* Documentation available on readthedocs https://ssl-mgr.readthedocs.io

