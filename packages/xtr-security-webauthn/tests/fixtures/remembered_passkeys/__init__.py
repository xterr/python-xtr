"""An application remembering its users, whose passkey sign-ins it may remember too.

``config.py`` holds a firewall signing users in with a passkey beside a
remember-me cookie signed over each user's security stamp, ``users.py`` the
users carrying that stamp and where it is kept, ``listeners.py`` the change of
stamp a changed factor makes, ``services.py`` the session storage, and
``routes.py`` the passkey routes beside a page naming the request's token.
"""

from __future__ import annotations
