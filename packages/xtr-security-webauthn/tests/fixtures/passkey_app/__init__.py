"""An application signing users in with a passkey, on one firewall keeping a session.

``config.py`` holds the security and passkey configuration, ``services.py`` the
session and rate-limiter storages the application registers, and ``routes.py``
the passkey routes beside a page telling the signed-in user and their token.
"""

from __future__ import annotations
