"""A firewall running the second step, as the step's own routes read it.

The enrolment routes serve whichever firewall claims their path, and keep the
user's factors in that firewall's realm. Each firewall running the step
contributes one of these, under its own name, as its step is built; a route
finds the one of the firewall serving the request, and a firewall that
contributed none runs no step, so the route answers it as it would a path it
never had.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["TwoFactorFirewall"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorFirewall:
    """A firewall running the second step, and what its step decides for the routes.

    Attributes:
        name: The firewall's name.
        realm: The realm the firewall keeps its users' second factors under.
        throttling: The qualifier of the listener counting the codes the
            firewall's step checks, or ``None`` when it counts none: a code
            confirming an enrolment is counted in the same count.
    """

    name: str
    realm: str
    throttling: str | None = None
