"""An application signing users in with a passkey, on one firewall keeping a session.

``config.py`` holds the security and passkey configuration, ``services.py`` the
session and rate-limiter storages the application registers.
"""

from __future__ import annotations
