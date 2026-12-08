"""The badge asking that the browser a second step is finished on be trusted."""

from __future__ import annotations

from typing import final, override

from xtr_security_http.authenticator.passport.badge.badge_interface import BadgeInterface

__all__ = ["TrustedDeviceBadge"]


@final
class TrustedDeviceBadge(BadgeInterface):
    """Marks a second step whose user asked to trust the browser.

    The authenticator of the second step adds it when the code form asked to
    trust the browser — or asked to be remembered, where the firewall has a
    remembered login trust the browser too. The badge decides nothing by
    itself: the browser is trusted once the login finished the whole second
    step, never by a login that only moved on to the next provider.
    """

    __slots__ = ()

    @override
    def is_resolved(self) -> bool:
        """Report resolved always: the badge is a note, never a condition."""
        return True
