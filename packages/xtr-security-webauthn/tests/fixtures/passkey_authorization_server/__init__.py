"""An authorization server whose end-users sign in with a passkey, then a code where owed.

``config.py`` describes the server, the firewall in front of its endpoints and
the second step; ``services.py`` registers the session storage, the one client
and the consent it was given; ``routes.py`` serves the server's and the
provider's endpoints.
"""

from __future__ import annotations
