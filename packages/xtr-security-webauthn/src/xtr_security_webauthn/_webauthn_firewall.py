"""A firewall running passkeys, as the passkey routes read it.

The passkey routes serve whichever firewall claims their path, and keep the
user's passkeys in that firewall's realm. Each firewall signing users in with a
passkey contributes one of these, under its own name; a route finds the one of
the firewall serving the request, and a firewall that contributed none runs no
passkeys, so the route answers it as it would a path it never had.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["WebauthnFirewall"]


@final
@dataclass(frozen=True, slots=True)
class WebauthnFirewall:
    """A firewall running passkeys, and what its sign-in decides for the routes.

    Attributes:
        name: The firewall's name.
        realm: The realm the firewall keeps its users' passkeys under.
        request_profile: The profile its sign-in's options are made of.
        creation_profile: The profile its registrations' options are made of.
        options_limiter: The qualifier the firewall's count of options asked
            is held under, or ``None`` when it counts none: a registration's
            options are counted in the same count.
    """

    name: str
    realm: str
    request_profile: str
    creation_profile: str
    options_limiter: str | None = None
