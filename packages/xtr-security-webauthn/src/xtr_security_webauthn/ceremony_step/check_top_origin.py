"""A ceremony run in a cross-origin frame is refused unless its top origin is accepted."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security_webauthn.exception.authenticator_response_verification_error import (
    AuthenticatorResponseVerificationError,
)

if TYPE_CHECKING:
    from .ceremony_context import CeremonyContext
    from .top_origin_validator_interface import TopOriginValidatorInterface

__all__ = ["CheckTopOrigin"]


@final
class CheckTopOrigin:
    """Refuses a cross-origin ceremony unless a validator accepts the page embedding it.

    A ceremony run in a frame of another origin says so in the client data,
    and names the top-level page; with no validator configured, no such
    ceremony is expected and every one is refused. One that says it is
    cross-origin without naming the top-level page, or names one while saying
    it is not, is refused too: there is nothing to weigh.
    """

    __slots__ = ("_validator",)

    def __init__(self, validator: TopOriginValidatorInterface | None = None) -> None:
        """Accept the top origins ``validator`` accepts, or none."""
        self._validator: TopOriginValidatorInterface | None = validator

    def process(self, context: CeremonyContext) -> None:
        """Refuse a cross-origin ceremony the validator does not accept.

        Raises:
            AuthenticatorResponseVerificationError: When it is refused.
        """
        client_data = context.client_data
        if client_data.top_origin is None and not client_data.cross_origin:
            return
        if client_data.top_origin is None or not client_data.cross_origin:
            raise AuthenticatorResponseVerificationError(
                "A cross-origin ceremony names its top origin, and only one does."
            )
        if self._validator is None:
            raise AuthenticatorResponseVerificationError(
                "A cross-origin ceremony was run, and no top origin is accepted."
            )
        self._validator.validate(client_data.top_origin)
