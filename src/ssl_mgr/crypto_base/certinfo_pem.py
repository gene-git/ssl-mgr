# SPDX-License-Identifier: GPL-2.0-or-later
# SPDX-FileCopyrightText: © 2023-present Gene C <arch@sapience.com>
"""
Given pem string with one or more components  return list of cert_info
for each component
"""
from .certinfo_utils import (key_pem_info, csr_pem_info, cert_pem_info)
from .certinfo import (CertInfo)


def _extract_label(line: str) -> tuple[str, str]:
    """
    Takes: -----BEGIN [LABEL]-----
    Returns (BEGIN, LABEL) or (END, LABEL)
    or ('', '') if not a PEM boundary line
    """
    line = line.strip()
    if not (line.startswith('-----') and line.endswith('-----')):
        return ('', '')

    key_label = line.strip('-').strip()
    (key, _sep, label) = key_label.partition(' ')
    if key not in ('BEGIN', 'END'):
        return ('', '')
    return (key, label)


def cert_split_pem_string(pemstring: str) -> list[tuple[str, str]]:
    """
    Certificate pem files are often concatenated.
    chain.pem for example contains multiple certs.
    Separate the components.
    We mark the "type" based on header:
    -----BEGIN [LABEL]-----
    ... data
    -----END [LABEL]-----
    [LABEL] can be :
        PRIVATE KEY, CERTIFICATE, CERTIFICATE REQUEST,

    Input: string with 1 or more PEM components
    Output: list of (label, pem)
    where label is one of the RFC 7468 labels

    Any text outside BEGIN/END blocks is ignored (e.g. "Bag Attributes"
    from pkcs12 exports or openssl text output).
    NB:
    For openssl trusted certificates there is ExtraData after the cert -
      which has the trust data.
      cryptography.x509 will not load this
      see : https://github.com/pyca/cryptography/issues/5242
    """
    pem_items: list[tuple[str, str]] = []
    if not pemstring:
        return pem_items

    in_block = False
    this_label = ''
    this_data = ''
    for line in pemstring.splitlines():
        (key, label) = _extract_label(line)

        if key == 'BEGIN':
            in_block = True
            this_label = label
            this_data = line.strip() + '\n'

        elif key == 'END' and in_block:
            this_data += line.strip() + '\n'
            pem_items.append((this_label, this_data))
            in_block = False
            this_data = ''

        elif in_block:
            this_data += line.strip() + '\n'

    return pem_items


def cert_info_from_pem_string(pemstring: str) -> list[CertInfo]:
    """
    Certificate pem files are often concatenated.
    chain.pem for example contains multiple certs.
    Separate the components and return cert info for each
    Each item can be cert, key or csr
    We mark the "type" based on header:
    -----BEGIN xxx-----
    xxx can be :
        PRIVATE KEY, CERTIFICATE, CERTIFICATE REQUEST, PUBLIC KEY,

    We currently do not handle:
        X509 CRL, PKCS7, CMS, ENCRYPTED PRIVATE KEY, ATTRIBUTE CERTIFICATE
    """
    cert_infos: list[CertInfo] = []

    pem_items = cert_split_pem_string(pemstring)
    if not pem_items:
        return cert_infos

    for (label, pem) in pem_items:

        pem_bytes = pem.encode()
        if 'KEY' in label and 'ENCRYPTED' not in label:
            info = key_pem_info(pem_bytes)

        elif 'REQUEST' in label:
            info = csr_pem_info(pem_bytes)

        elif 'CERTIFICATE' in label:
            info = cert_pem_info(pem_bytes)

        else:
            # unsupported = try cert
            info = cert_pem_info(pem_bytes)

        cert_infos.append(info)
    return cert_infos
