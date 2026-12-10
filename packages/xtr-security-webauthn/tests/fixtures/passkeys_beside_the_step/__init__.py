"""An application signing users in with a password or a passkey, and asking a code of some.

``config.py`` holds two firewalls on one realm — ``main`` running the second
step, ``other`` not — and the step's configuration in each environment;
``services.py`` the session and rate-limiter storages; ``listeners.py`` what the
application hears of the email the mailer sends; and ``routes.py`` the passkey
routes, the step's own routes, and pages naming the signed-in token.
"""

from __future__ import annotations
