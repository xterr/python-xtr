"""An application offering an authenticator app as a second factor beside passkeys.

``config.py`` holds a firewall signing users in with a passkey and the
second-factor bundle's configuration — no firewall runs the step —
``services.py`` the session storage, and ``routes.py`` the passkey routes.
"""

from __future__ import annotations
