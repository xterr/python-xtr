"""A served application authenticating users and rendering templates, for the bridge tests.

The kernel scans this package: the token handler, the user provider, the session storage and
the configuration are picked up, so a test drives real firewalls over ``httpx.ASGITransport``
and reads what the templates say of each request's user and forgery tokens.
"""

from __future__ import annotations
