.. SPDX-License-Identifier: GPL-2.0-or-later

.. _Appendix:

========
Appendix
========

.. _Dealing with Possible Problems:

Dealing with Possible Problems
==============================

Once the configuration files are set up it can be helpful to start with self-signed CA root
certificate and a local CA intermediate certificate (signed by that root cert). Use the 
local intermediate cert to sign your application certificates.

Once this is all working then try using Letsencrypt CA. Upon successful completion
the *certs* directory holds all outputs including historical data (older certs and so on).

A subset of the output data is then copied to the production directory.
It may also be copied to remote servers if configs request that. After certs are 
updated and copied then the list of programs to run specified in the *post_copy_cmd* 
config variable will be run. 

If there is a problem for some reason, then updating production will be avoided
to minimize any production impact. It is conceivable that 
after some error conditions, the production cert directory could get out of sync.
Or a server reboot while production certs are being updated.

On any subsequent run after experiencing some error condition, 
When *sslm-mgr* starts, it detects if any production cert files are
out of sync. If so,  a warning is issued and production cert dirs are updated 
and servers are restarted.

Manual intervention should not be required but if you need it for some reason,
the *dev* option gives ability to force production resync and to restart
servers.

This can be done using dev options:

.. code-block:: bash

    sslm-mgr dev --force --certs-to-prod

to bring production back in sync. To restart the servers use:

.. code-block:: bash

    sslm-mgr dev --force-server-restarts

And you may alos want to renew the certs:

.. code-block:: bash

    sslm-mgr -renew

and wait the usual 2-3 hours and roll as usual:

.. code-block:: bash

    sslm-mgr -roll


Self Signed CA
==============

The *examples/ca-self* directory has sample how to do this. The CA has a self-signed root certificate
(*my-root*) along with an intermediate certificate (*my-int*) which is signed by the root cert. 
Other certs are then signed by the intermediate certificate.

The 2 public CA certs then need to be added to the linux certificate trust store. To do this copy
each cert as below and update the trust store:

.. code-block:: bash

   cp certs/ca/my-root/curr/cert.pem /etc/ca-certificates/trust-source/anchors/my-root.pem
   cp certs/ca/my-int/curr/cert.pem /etc/ca-certificates/trust-source/anchors/my-int.pem
   update-ca-trust

Since browsers do not typically use the system certificate store the same certs will need to be imported
into each browser. This can be dont manually in the GUI or using *certutil* provided by the *nss* package.
Modern browsers typically keep the certificates in a file called *cert9.db* which can be updated
using for example something like this (untested):

.. code-block:: bash

    cert9='<path-to>/cert9.db'
    cdir=$(dirname $cert9)
    certutil -A -n "my-int" -t "TC,C,TC" -i xxx/my-int/curr/cert.pem -d sql:$cdir

Please see *certutil* man pages for more info.

Sample Cron File
================

The cron mail using html style has similar appearence to running in a terminal.

.. code-block:: bash

    #
    # Renew certs
    #  - certs renew (check) daily afternoon and roll 3 hours later
    #    plus one extra roll in case of lags

    # Ascii
    # 30 14 * * * root /usr/bin/sslm-mgr -renew
    # 30 17 * * * root /usr/bin/sslm-mgr -roll
    # 30 20 * * * root /usr/bin/sslm-mgr -roll

    # html
    CONTENT_TYPE="text/html; charset=utf-8"
    30 14 * * * root /usr/bin/sslm-mgr --style html -renew
    30 17 * * * root /usr/bin/sslm-mgr --style html -roll
    30 20 * * * root /usr/bin/sslm-mgr --style html -roll
    CONTENT_TYPE="text/plain; charset=utf-8"



Config conf.d/ca-info.yaml
==========================

.. code-block:: yaml

    ---
    le-dns:             # Used to sign client certs
      ca_desc: 'Letsencrypt: dns-01 validation'
      ca_type: certbot
      ca_validation: dns-01
      # ca_preferred_acme_profile: tlsserver     (default)

    le-http:            # Used to sign client certs
      ca_desc: 'Letsencrypt: http-01 validation'
      ca_type: certbot
      ca_validation: http-01

    my-root:            # To sign our own intermediate certs
      ca_desc: 'My Self signed root : EC signs my intermediate certs'
      ca_type: self

    my-int:             # Used to sign client certs
      ca_desc: 'My intermediate : EC signs client certs'
      ca_type: local


.. _config-ssl-mgr:

Config conf.d/ssl-mgr.yaml
==========================

.. code-block:: bash

    ---
    globals:
      verb: true
      sslm_auth_hook: /usr/lib/ssl-mgr/sslm-auth-hook
      prod_cert_dir: /etc/ssl-mgr/prod-certs
      logdir: /var/log/ssl-mgr/ssl-mgr/Logs
      certbot_log_keep: 20
      clean_keep: 10
      min_roll_mins: 90
      dns_check_delay: 240
      dns_xtra_ns:
        - 1.1.1.1
        - 8.8.8.8
        - 9.9.9.9
        - 208.67.222.222
      post_copy_cmd:
        -   - example.com
            - /etc/ssl-mgr/tools/update-permissions
        -   - voip.example.com
            - /etc/ssl-mgr/tools/voip-checker
    renew_info: {}
    groups:
      - active: true
        domain: example.net
        services:
          - web-ec
      - active: true
        domain: example.com
        services:
          - mail-ec
          - mail-rsa
          - web-ec
      - active: true
        domain: ca
        services:
          - my-root
          - my-sub
    dns_primary:
      - domain: default
        server: 10.1.2.3
        port: 10053
      - domain: example.com
        server: 10.1.2.3
        port: 10053
    dns:
      restart_cmd: /etc/dns_tools/scripts/resign.sh
      acme_dir: /etc/dns_tool/dns/external/staging/zones/include-acme
      tlsa_dirs:
        - /etc/dns_tool/internal/staging/zones/include-tlsa
        - /etc/dns_tool/external/staging/zones/include-tlsa
      depends:
        - dns
    smtp:
      servers:
        - s1.internal.example.com
        - s2.internal.example.com
      svc_depends:
        -   - example.com
            -   - mail-rsa
                - mail-ec
      restart_cmd: /usr/bin/postfix reload
      depends:
        - dns
    imap:
      servers:
        - imap.internal.example.com
      restart_cmd: /usr/bin/systemctl reload dovecot
      svc_depends:
        -   - example.com
            -   - mail-rsa
                - mail-ec
    web:
      servers:
        - web.internal.example.com
      restart_cmd: /usr/bin/systemctl reload nginx
      server_dir: /srv/http/Sites
      svc_depends:
        -   - any
            -   - web-ec
    other:
      servers:
        - backup.internal.example.com
        - voip.internal.example.com



Config Service : example.com/mail-ec.yaml
=========================================

.. code-block:: bash

    ---
    name: Example.com Mail
    group: example.com
    service: mail-ec
    signing_ca: le-dns
    dane_tls:
     - port: 25
       proto: tcp
       usage:  3
       selector: 1
       match_type: 1
       subtype: MX
    KeyOpts:
      ktype: ec
      ec_algo: secp384r1
    X509:
      CN: example.com
      O: Example Company
      OU: IT Mail
      L: ''
      ST: ''
      C: US
      email: hostmaster@example.com
      sans:
        - example.com
        - smtp.example.com
        - imap.example.com


Directory tree structure
========================

Directory Structure. By default we only use EC keys, can add RSA if required.
We use 'ec' as a label to keep things clear and allow easy way to change to new
key types (RSA or other).

Input:

.. code-block:: bash

    conf.d/
        ssl-mgr.yaml
        ca-info.yaml
        
        example.com/
            mail-ec.yaml
            mail-rsa.yaml
            web-ec.yaml

        example.net/
            web-ec.yaml

        ca/
            my-root.yaml
            my-int.yaml
        ...


Output - Final Production Certs:

.. code-block:: bash

    prod-certs/
        example.com/
            tlsa.example.com

            mail-ec/
                curr/
                    privkey.pem
                    csr.pem
                    chain.pem
                    fullchain.pem
                    cert.pem
                    bundle.pem
                    tlsa.rr
                    info
            web-ec/
                ...
            ...

Output - Internal Data

.. code-block:: bash

    certs/
        example.com/
            tlsa.example.com

            mail-ec/
                curr -> db/date1
                next -> db/date2

                db/date1/
                    csr.pem
                    privkey.pem
                    cert.pem
                    chain.pem
                    fullchain.pem
                    bundle.pem
                    tlsa.rr
                cb/
                    [files used by cerbot]

            web-ec/
                curr -> db/date1
                next -> db/date2

                db/date1/
                    ...
                cb/
                    [files used by cerbot]

            .. other services

        example.net/
            ...

Diffie-Hellman Parameters
=========================

These are now deprecated (`rfc_10015`_). They are no longer needed.
Both fixed number of bits and finite field DH  `rfc_7919`_. ssl-mgr has therefore 
dropped the executable *sslm-dhparm*.

.. _rfc_7919: https://datatracker.ietf.org/doc/html/rfc7919
.. _rfc_10015: https://www.rfc-editor.org/info/rfc10015/

Installation
============

Available on
 * `Github <https://github.com/gene-git/ssl-mgr>`_
 * `Archlinux AUR <https://aur.archlinux.org/packages/ssl-mgr>`_

On Arch you can build using the provided PKGBUILD in the packaging directory or from the AUR.
To build manually, clone the repo and :

 .. code-block:: bash

        ./scripts/do-build
        ./scripts/do-install <destination-directory>

Dependencies
============

* Run Time :

  =================== ==================================
  Package             Comment
  =================== ==================================
  bash
  certbot             The acme client
  python              3.14 or later
  pyconcurrent       
  python-cryptography
  python-dateutil
  python-dnspython           
  python-lockmgr      Ensure 1 app runs at a time
  python-rich         
  python-ruamel-yaml
  =================== ==================================

* Optional

  =================== ==================================
  dns_tools          
  =================== ==================================


* Building Package:

  =================== ==================================
  Package             Comment
  =================== ==================================
  git
  meson              
  meson-python
  rsync
  =================== ==================================

