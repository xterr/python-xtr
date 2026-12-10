"""An application whose routes file moves the passkey routes, leaves one out, and adds one.

``config.py`` holds a firewall signing users in with a passkey beside one that
runs none, ``services.py`` the session storage, and ``routes.py`` the passkey
routes under ``/settings`` — the removal left out — the list again on the
other firewall, and the passkey page.
"""

from __future__ import annotations
