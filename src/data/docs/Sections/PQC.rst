
.. _Post_Quantum_Crypto:


=========================
Post Quantum Cryptography
=========================

With the advent of post quantum cryptography (PQC) and the increasingly visible weakness
of RSA in particular and perhaps even elliptic curve crypto, it is becoming increadingly 
important to provide stronger algos.

We support 3 NIST approved ML-DSA algorithms:

- ml-dsa-44
- ml-dsa-65
- ml-dsa-87

As of now, these are only usable by local and self-signed CAs and in certs signed by them.
Specifially, a self-signed root certificate using ML-DSA and a local intermediate
cert using ML-DSA that is signed by that root cert can be generated. That intermediate
cert can then be used to sign certificates which may also use ML-DSA.

This can be used for local servers since modern clients support these ML-DSA certs. For example 
recent versions of Chrome/Brave support them just fine. Of course those private CA certs must be installed
to browsers unlike with trusted CAs.

A working example is available in the the examples/ca-self directory.
This has two root certificates and two intermediate certificats:

- my-root : self signed cert using EC
- my-int  : intermediate signing cert, signed by my-root
- my-root-mldsa : self signed cert using ML-DSA-65
- my-int-mldsa : intermediate signed cert using ML-DSA-65 signed by my-root-mldsa

These are created by running the script::

    ./make-ca

To vewi the cert information run:

    ./info-ca

These intermediate local CA certs are then used to sign certs for example.com. 
To create the two certs for example.com:

- web-self
- test-mldsa-self

run::
    
    refresh-certs

To see the cert information simply run::

    ./info-certs

This should show something like::

    Expires  : 2031-12-04 14:55:56 UTC (1824d 23:59:27)
    Issued   : 2026-12-05 14:55:56 UTC (   0d 00:00:32 ago) (1825 day cert)
    Issuer   : 1.2.840.113549.1.9.1=hostmaster@example.com,OU=,O=My IT Certs,L=,ST=,C=US,CN=My-Int-mldsa
    Subject  : 1.2.840.113549.1.9.1=hostmaster@example.com,OU=IT web,O=Example IT Dept,L=,ST=,C=US,CN=example.com
    Sans     : example.com, int.example.com, xxx.int.example.com, 10.1.1.10,
               10.1.1.11,
    Pubkey   : pubkey-ml-dsa-65


Web Servers and ML-DSA
----------------------

Before ML-DSA can be used on public facing web servers there needs to be support for
them.
These PQC certs are quite a bit larger than EC or RSA certs and it seems that the plan
is not to use them directly, rather a new scheme called Merkle Tree Certificates, MTC, is 
likely to be used.
In the MTC scheme individual certs are hashed in batches and the hash trees are
updated periodically so that browsers can do fast local lookups using the hash tree.

That's the very basic idea. While there is active testing, MTC is still in RFC draft (not final), 
and neither CAs nor browsers nor web servers currently support MTC. MTC specifies how
the X.509 certificate can be used. The key choice remains separate.

Once they do, ssl-mgr will be updated accordingly and ML-DSA support preps us to use 
them together with MTC.

The work to support ML-DSA keys
