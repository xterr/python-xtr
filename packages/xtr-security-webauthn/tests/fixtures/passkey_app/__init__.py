"""An application signing users in with a passkey, on one firewall keeping a session.

``config.py`` holds the security and passkey configuration of each
environment, ``anchors.py`` the authority the trusted one takes attestations
under, ``services.py`` the session and rate-limiter storages the application
registers, ``listeners.py`` what it hears of a user's changed factors, and
``routes.py`` the passkey routes beside a page telling the signed-in user and
their token and one only a verified passkey reaches.
"""

from __future__ import annotations
