Recent Updates
==============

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

