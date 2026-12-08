"""The badges a submission of the code form carries besides its code."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_security_http.authenticator.passport.badge.csrf_token_badge import CsrfTokenBadge
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge

from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)

from ._submitted_parameters import submitted_flag, submitted_value
from .passport.badge.trusted_device_badge import TrustedDeviceBadge

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_http.authenticator.passport.badge.badge_interface import BadgeInterface

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )

__all__ = ["PassportBadges"]


@final
@dataclass(frozen=True, slots=True)
class PassportBadges:
    """Reads the badges a submission of the code form carries, as the firewall's step is set.

    Beside the code, a passport of the second step asks again for the
    remember-me cookie the first factor's login asked for and the step held
    back, carries the form's forgery token when the form has one, and — where
    users may trust a browser — the badge asking to trust it, when the form
    asked or, with ``remember_me_sets_trusted``, when the first factor's
    login asked to be remembered.

    Attributes:
        post_only: Whether only a POST body is read, never the query.
        trusted_devices: Whether users may trust a browser to skip the step.
        trusted_parameter_name: The field the form asks to trust the browser
            under.
        remember_me_sets_trusted: Whether a login asking to be remembered
            asks to trust the browser too.
        csrf_parameter: The field the form carries its forgery token under.
        csrf_token_id: The id the forgery token is minted under, or ``None``
            when the form carries none.
    """

    post_only: bool
    trusted_devices: bool
    trusted_parameter_name: str
    remember_me_sets_trusted: bool
    csrf_parameter: str
    csrf_token_id: str | None

    async def of(
        self,
        request: ServerRequestInterface,
        pending: TwoFactorTokenInterface,
    ) -> list[BadgeInterface]:
        """Return the badges the submission ``request`` carries for ``pending``."""
        badges: list[BadgeInterface] = []
        if pending.has_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME):
            badges.append(RememberMeBadge().enable())
        if self.trusted_devices and await self._asks_to_trust(request, pending):
            badges.append(TrustedDeviceBadge())
        if self.csrf_token_id is not None:
            csrf_token = await submitted_value(
                request,
                self.csrf_parameter,
                post_only=self.post_only,
            )
            badges.append(CsrfTokenBadge(self.csrf_token_id, csrf_token))
        return badges

    async def _asks_to_trust(
        self,
        request: ServerRequestInterface,
        pending: TwoFactorTokenInterface,
    ) -> bool:
        """Tell whether the submission asks to trust the browser.

        The form's own field says so, or — where a remembered login trusts
        the browser too — the first factor's login having asked to be
        remembered.
        """
        if self.remember_me_sets_trusted and pending.has_attribute(
            TwoFactorTokenAttributes.USE_REMEMBER_ME,
        ):
            return True
        return await submitted_flag(
            request,
            self.trusted_parameter_name,
            post_only=self.post_only,
        )
