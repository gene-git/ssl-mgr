"""Test-only stand-in for dnspython: every query fails (no network in tests)."""
from . import exception, resolver  # noqa: F401
