"""An application keeping its passkeys in a database, on a connection a test points at a file.

``config.py`` holds a firewall signing users in with a passkey, the passkeys
kept on the default connection, and that connection; ``services.py`` the
session storage; and ``routes.py`` the passkey routes.
"""

from __future__ import annotations
