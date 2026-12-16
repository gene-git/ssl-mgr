Changelog
=========

Tags
====

.. code-block:: text

	2.2.0 (2024-03-29) -> 9.2.0 (2026-12-16)
	118 commits.

Commits
=======


* 2026-12-16  : **9.2.0**

.. code-block:: text

              - **9.2.0**
                * Fix: status now shows the first SAN when there is no subject CN
                * Fix: Limit certbot logs kept in *<logdir>/letsencrypt*
                       New global config *certbot_log_keep* (default 20) passed as
                       certbot option ``--max-log-backups``.
                       Logs above the limit, including left overs from certbot default of 1000,
                       are removed after each certbot run.

* 2026-12-16  : **9.1.0, origin/master**

.. code-block:: text

              - **9.1.0**  Fix: Sans not displayed for newer certs without X509 Subject

* 2026-12-16  : **9.0.3**

.. code-block:: text

              - 9.0.3** Improve --status output formatt of list of SANs

* 2026-12-16  : **9.0.2**

.. code-block:: text

              - **9.0.2**
            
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

* 2026-12-10  : **8.6.0**

.. code-block:: text

              - **8.6.0**
                * Fix html output
                  Long lines were wrapped at 80 columns.
 2026-12-09   ⋯

.. code-block:: text

              - rst format fix for Changes-recent.rst

* 2026-12-09  : **8.5.0**

.. code-block:: text

              - * Better output
                  - New --style <value> option : unicode, ascii.color, ascii and html
                  By default uses unicode when stdout is a tty, otherwise ascii.
            
                  If using cron that sends email (cronie or fcrontab) you can now have that
                  use html. For example, this crontab file using:
            
                    CONTENT_TYPE="text/html; charset=utf-8
                    30 14 * * * root /usr/bin/sslm-mgr --style html -renew
                    30 17 * * * root /usr/bin/sslm-mgr --style html -roll
            
                  will have the cron email use html and have a similar appearance to
                  manual runs in a terminal.
            
                  - New dependency python-rich
                  - Note that while this touches a lot of files most are trivial changes to output loggin/messaging

* 2026-12-05  : **8.4.0**

.. code-block:: text

              - **8.4.0**
                * PQC : Add support for ML-DSA keys
                  - N.B. These are not yet supported by letsencrypt
                  - They can be used internally where self signed certs are acceptable.
            
                  See the manual section *Post Quantum Cryptography* for more information and examples.
 2026-12-04   ⋯

.. code-block:: text

              - Add missed Changes-recent file

* 2026-12-03  : **8.3.0**

.. code-block:: text

              - **8.3.0 : No More Diffie-Hellman**
                * sslm-dhparm has been removed as it is no longer needed.
            
                  - Finite Field Diffie Hellman (which replaced earlier DH) as is now also deprecated.
                  - See `RFC 10015 <https://www.rfc-editor.org/info/rfc10015/>`_

* 2026-12-02  : **8.2.0**

.. code-block:: text

              - **8.2.0**
                * Drop support for legacy DSA. New versions of cryptography are deprecating it.
                  This was only being used to parse legacy certs.
            
                  Fixes this warning from the cryptography module:
                  /usr/lib/python3.14/site-packages/ssl_mgr/crypto_base/crypto_types.py:78:
                  CryptographyDeprecationWarning: DSA is deprecated and support will be removed in a future release.
                  Use a more modern signature algorithm.

* 2026-10-07  : **8.0.2**

.. code-block:: text

              - **8.0.2**
                * Documentation available on readthedocs https://ssl-mgr.readthedocs.io

* 2026-09-06  : **8.0.1**

.. code-block:: text

              - **8.0.0**
            
                * Use meson / meson-python for build and package management.
                * Code review

* 2026-07-30  : **7.8.1**

.. code-block:: text

              - 7.8.1 - update version in pyproject.toml

* 2026-07-30  : **7.8.0**

.. code-block:: text

              - **7.8.0**
            
                * Expiration & Issue format improvements

* 2026-07-14  : **7.7.0**

.. code-block:: text

              - **7.7.0**
            
                * Improve the the time to renew decision days.
                  We now use a piece-wise linear function instead of piece-wise constant.
                  For example, given 45 certs renew with 10 days to expiry and 90 certs with 30 days,
                  a cert with expiration in between 45 and 90 would use a renew days target that
                  is linearly interpolated between 10 and 30 days.

* 2026-07-13  : **7.6.0**

.. code-block:: text

              - **version 7.6.0**
            
                * Fixes an issue where a 45 day cert with original days to expiration less than 45, (e.g. 44.5)
                  was renewing with 5 days remaining instead of 10 days remaining. This was happening as the
                  code was using the renewal target for 10 certs instead of 45 day certs.
            
                * Self and Local signed certs: Remove outdated 90 floor on cert expiration.
            
                * Add type support for post quantum mldsa, mlkem to avoid type check warnings.
                  Were not using this types, but they are supported by python cryptography.
            
                * Add .nvchecker.toml file (pkgctl version check)
            
                * Modify the check script for pycodestyle leading to couple small style changes in code.
 2026-04-07   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2026-04-07  : **7.5.0**

.. code-block:: text

              - Fix installer bug which installed sslm-verify with trailing ","
                Doc improvements
 2026-04-04   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2026-04-04  : **7.4.0**

.. code-block:: text

              - **Version 7.4.0**
            
                * DANE TLSA record now supports a time-to-live (TTL). It is specifed in the service file:
            
                  dane_tls_ttl = 3600
                  dane_tls = [[25, 'tcp', 3, 1, 1, 'MX']]
            
                  If dane_tls_ttl is not set, it defaults to 1800 seconds (30 minutes).
                  Earlier versions inherited the TTL for the DNS zone.
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2026-04-04  : **7.3.0**

.. code-block:: text

              - Add new sslm-tlsa-hash app to repo
              - **Version 7.3.0**
            
                * Fix Typo that broke generation of DANE TLSA files.
                * New tool: sslm-tlsa-hash
            
                  Given a cert, generate the DANE TLSA hash using internal tools and using openssl.
                  Confirm they match. Once TLSA records are created, you can now double check the cert hash
                  is correct.
            
                * Coming soon: support for DNS-PERSIST-01
                  See `Letsecnrypt Blog <https://letsencrypt.org/2026/02/18/dns-persist-01>`_ and
                  preliminary `Draft spec <https://datatracker.ietf.org/doc/html/draft-ietf-acme-dns-persist-00>`_.
 2026-01-09   ⋯

.. code-block:: text

              - Update license sting in pyproject
 2026-01-06   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2026-01-06  : **7.2.0**

.. code-block:: text

              - **Version 7.2.0**
            
                * Code Reorg
                * Switch packaging from hatch to uv
                * Testing to confirm all working correctly on python 3.14.2
                * New dependency: pyconcurrent is now required instead of optional (code simplification):
            
                  Available on `Github <https://github.com/gene-git/pyconcurrent>`_
                  and `AUR <https://aur.archlinux.org/packages/pyconcurrent>`_
 2025-12-22   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-12-22  : **7.1.1**

.. code-block:: text

              - Docs/conf.py: fix exclude_patterns to ignore rst files not used in pdf/html
 2025-12-21   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-12-21  : **7.1.0**

.. code-block:: text

              - Oops! Remove accidentally left debug in "-roll" code
 2025-12-20   ⋯

.. code-block:: text

              - Small readme tweak
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-12-20  : **7.0.2**

.. code-block:: text

              - Add note about Docs/Changes-7.x.rst to readme since github does
                  not handle rst references correctly
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-12-20  : **7.0.1**

.. code-block:: text

              - Installer fix - license file in different directory
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-12-20  : **7.0.0**

.. code-block:: text

              - Release 7.0.0
                These are to support upcoming Letsencrypt changes.
                 - ACME profiles
                 - Root Certs
                 - ca_preferred_chain option - stop using this
                 - ca_preferred_acme_profile (default tlsserver)
                 - Renew Timing - handle shortlived certs using original lifetime in renew decision
                 - New config [renew_info] to control renew timing
                 - Original lifetime now displayed by sslm-mgr and sslm-info
                 - now licensed under GPL-2.0-or-later
 2025-11-06   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-11-06  : **6.4.0**

.. code-block:: text

              - Bug fix whereby state machine can lose track of changes
 2025-09-08   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf
              - It is possible that production certs can occasionally get out of sync.
                Not sure how this can happen under normal circumstances. One possible
                scenario is server reboot while production certs are being updated.
            
                When sslm-mgr starts, it checks for production certs being
                out of sync and issues a warning if they are.
            
                In previous version, it logged recommended commands to remediate.
                This change automates that and removes the need for manual
                intervention.
            
                In current version, if production certs are out of sync, this is logged
                and then they are automatically synced and servers restarted.

* 2025-07-10  : **6.3.0**

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-07-10  : **6.2.0**

.. code-block:: text

              - Make sure all changes to certs/ are properly marked so that production is updated for any change.
                Fix buglet with min_roll_mins option.
              - Update readme
              - Update to README
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-07-10  : **6.1.0**

.. code-block:: text

              - *Version 6.1 :*
            
                * New integrity check.
            
                  On each run *sslm-mgr* validates that the production directory is up to date
                  and consistent with the current suite of certificates, keys and TLSA files.
            
                  If not, it explains what the problem is and suggests possible ways to proceed.
            
                  Note that the first run after updating to *6.1* it will
                  automatically re-sync production directory if necessary. No action is
                  required by you.
            
                * Keep certs and production certs fully synced.
            
                  Includes removing *next* directory from production after the *roll*
                  has happened and *next* is no longer needed. This change allows us to check
                  that production is correctly synchronized. Earlier versions did not
                  remove any files from production, needed or not.
            
                * New dev option *--force-server-restarts*.
            
                * Add ability to specif the top level directory (where configs and outputs
                  are read from / saved to) via environment variable *SSL_MGR_TOPDIR*.
            
                * External programs are run using a local copy of *run_prog()* from
                  the *pyconcurrent* module.
                You can also install *pyconcurrent* which will ensure the latest
                  version is always used.
 2025-07-08   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-07-08  : **6.0.0**

.. code-block:: text

              - New **major version 6.0* released. Includes:
            
                    * PEP-8, PEP-257 and PEP-484 style and type annotations.
                    * Major re-write and tidy ups.
                    * Split up various modules (e.g. certs -> 5 separate crypto modules.)
                    * Ensure config and command line options are 100% backward compatible.
                    * Improve 2 config values:
            
                      Background: Local CAs have self-signed a root CA certificate which is then used
                      to sign an intermediate CA cert.  The intermediate CA is in turn used to sign
                      application certificates.
            
                      * ca-info.conf: Intermediate local CA entries.
            
                        * ca_type = "local" is preferred to "self" (NB both work).
                          "self" should still be used for self-signed root CAs where it
                          makes more sense.
            
                      * CA service config file for self-signed root certificate:
            
                        *  "signing_ca" = "self" is now preferred to an empty string (NB Both work).
            
                      * These 2 changes are optional but preferred. No other config file changes.
            
                    * Simplify logging code.
 2025-03-11   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-03-11  : **5.7.1**

.. code-block:: text

              - After latex update we needed to fix building latex pdf to avoid error
 2025-02-28   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-02-28  : **5.7.0**

.. code-block:: text

              - DANE update:
                  for port 25 tlsa records are generated for each MX record same as always.
                  But now, if port is not 25, then TLSA records are for each subdomain in the x509 SAN domain list.
                  There is also a capability to specify this with additional elemein in the dane_tls item which can be "MX" or "SANS"
                Expand dane tlsa example config file
 2025-02-09   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-02-09  : **5.6.0**

.. code-block:: text

              - Less logging to stdout when not verbose. Keep details in log file
                Increase default saved logs to 200k plus 4 backup files
                Avoid double log of cert expiration when renewing.
                  Once when checking and again when renewing
                fix: time_to_renew() now returns the expiration string and caller chooses to log or not
                small logging improvements
 2025-01-10   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2025-01-10  : **5.4.0**

.. code-block:: text

              - Time to cert expiration now shown with more granularity
 2024-12-31   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-12-31  : **5.2.0**

.. code-block:: text

              - Git tags are now signed.
                Add git signing key to Arch Package
                Bump python vers
 2024-12-16   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-12-16  : **5.1.0**

.. code-block:: text

              - Add support for certbot "--preferred-chain" flag in ca-info.conf
                  New config for letsencrypt CA : preferred_chain defaults to unset (uses LE default).
                   e.g. to switch to newer ECC root set: ca_preferred_chain = "ISRG Root X2"
 2024-12-13   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-12-13  : **5.0.0**

.. code-block:: text

              - Bug Fix: Its not an error if copy_file(src, dst) when src non-existent.
                  => copying to production failed incorrectly if a tlsa file was missing when none was needed/generated
 2024-11-27   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-11-27  : **4.9.0**

.. code-block:: text

              - Fix typo in dns server when separate server provided for specific domain(s)
                conf.d/ssl-mgr.conf - services can now be wildcard services (ALL or *)
                  Every file in group directory that is a service config will be included as service
                add self signed wild card example
                Fix bug with sslm-info not showing IP addresses in SAN
 2024-10-21   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-10-21  : **4.5.0**

.. code-block:: text

               - * New config variable : renew_expire_days_spread (default 0)
                   When set to value > 0, renew will happen between expiry_days ±spread days.
                   Where spread days is randomly drawn from a uniform distribution between -spread and spread.
                   Using this keeps the average renewal time the same but with multiple certificates
                   this helps renewals not all fall on same day even if have same expiration.
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-10-21  : **4.4.0**

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf
              - use ipaddress instead of netaddr
                Improve messages; more compact
                Some lint picking
 2024-08-18   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-08-18  : **4.3.0**

.. code-block:: text

                  - New config option *post_copy_cmd*
            
                       For each server getting copies of certs may run this command on machine on which sslm-mgr is running.
                       The command is passed server hostname as an argument.
                       Usage Example: if a server needs a file permission change for an application user to read private key(s).
                       This option is a list of *[server-host, command]* pairs
 2024-08-17   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-08-17  : **4.2.0**

.. code-block:: text

              - X509v3 Extended Key Usage adds "Time Stamping"
            
                Changed sslm-dhparm to generate RFC-7919
                   Negotiated Finite Field Diffie-Hellman Ephemeral Parameters files - with the default
                   now set to ffdhe8192 instead of ffdhe4096. User options -k overrides the default as usual
                   NB push prod certs to all servers using: sslm-mgr dev -certs-prod
                   NB TLSv1.3 restricts DH key exchange to named groups only.
            
                openssl trusted certificates there is ExtraData after the cert
                   which has the trust data. cryptography.x509 will not load this so strip it off.
                   see : https://github.com/pyca/cryptography/issues/5242
 2024-06-11   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-06-11  : **4.0.2**

.. code-block:: text

              - Tweak readme
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-06-11  : **4.0.1**

.. code-block:: text

              - Add netaddr as a dependency (used for having IP addresses in alt-names)
                Add couple of comments to end of readme about using self-signed certs
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-06-11  : **4.0.0**

.. code-block:: text

              - Bug fix: CA certs need to be marked as CA and set certificate signing ability
 2024-05-29   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-29  : **3.7.0**

.. code-block:: text

                  - Add comment to Readme about new self signed CA example
                    Tweak log message on cert expiration
 2024-05-28   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-28  : **3.6.0**

.. code-block:: text

                  - Skip writing tlsa file if woule be empty.
                    Be more tolerant of missing input
                    Add working example for self signed web server
 2024-05-26   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-26  : **3.5.0**

.. code-block:: text

              - bug fix with self signed root cert expiration not using sign_end_days in config
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-26  : **3.4.0**

.. code-block:: text

              - bugfix for self signed cert - fix argument typo
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-26  : **3.3.0**

.. code-block:: text

              - Avoid errors when missing servers
 2024-05-22   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-22  : **3.2.4**

.. code-block:: text

              - README updates
 2024-05-21   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-21  : **3.2.2**

.. code-block:: text

              - More readme updates
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-21  : **3.2.1**

.. code-block:: text

              - update readme
 2024-05-20   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-20  : **3.2.0**

.. code-block:: text

              - Tweak logging - more info about nameserver checks and visually tidier
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-05-20  : **3.1.1**

.. code-block:: text

              - Seems possible that letsencrypt dns-01 may not always use the apex domain
                    authoritative servers or perhaps their (secondary) check can lag more. At least it seems that way lately.
                    We tackle this with the addition of 2 new variables to the top level config:
                    See README : dns-check-delay and dns_xtra_ns.
                improve the way nameservers are checked for being up to date with acme challenges.
                    First check the primary has all the acme challenge TXT records. Then check
                    all nameservers, including the *xtra_ns* have the same serial as the primary
                Code improvements and cleanup in dns module.
                buglet whereby the cleanup code was incorrectly calling for dns nameserver validation.
 2024-04-23   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-04-23  : **2.5.0**

.. code-block:: text

              - Adjust for upcoming python changes.
                Some argparse options have been deprecated in 3.12 and will be removed in 3.14
 2024-04-21   ⋯

.. code-block:: text

              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-04-21  : **2.4.0**

.. code-block:: text

              - Enhance non-dns restart_cmd to allow a list of commands. Useful for postfix when using sni_maps which must be rebuilt to get new certificates
 2024-03-29   ⋯

.. code-block:: text

              - remove duplicate depends in PKGBUILD
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-03-29  : **2.3.1**

.. code-block:: text

              - more little readme changes
              - minor readme tweak
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-03-29  : **2.3.0**

.. code-block:: text

              - Add PKGBUILD depends : certbot and optdepends: dns_tools
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-03-29  : **2.2.1**

.. code-block:: text

              - update Docs/Changelog.rst
              - update project version
              - Fix typo in PKGBUILD
              - update Docs/Changelog.rst Docs/ssl-mgr.pdf

* 2024-03-29  : **2.2.0**

.. code-block:: text

              - update cron sample file comment
              - Initial Commit


