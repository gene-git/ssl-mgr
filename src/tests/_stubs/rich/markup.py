"""Test-only stand-in for rich.markup."""
import re


def escape(txt):
    return re.sub(r'(\\*)(\[[a-zA-Z#/@].*?\])', r'\1\\\2', txt)
