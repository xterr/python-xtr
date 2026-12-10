"""How a sign-in's options are made: one named profile."""

from __future__ import annotations

# The kernel reads a configuration's annotations at runtime, so the value types
# cannot hide under TYPE_CHECKING.
from dataclasses import dataclass

from xtr_security_webauthn._timeouts import DEFAULT_TIMEOUT
from xtr_security_webauthn.public_key_credential_hint import (  # noqa: TC001 -- read at runtime by the kernel
    PublicKeyCredentialHint,
)
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

from ._profile_checks import refuse_an_unusable_profile

__all__ = ["RequestProfileConfig"]


@dataclass(frozen=True, slots=True)
class RequestProfileConfig:
    """What a sign-in asks the browser for, under one name a firewall picks it by.

    The default prefers that the authenticator verify its user, which a
    passkey sign-in then records as two factors; a deployment needing that
    every time asks ``"required"``.

    Attributes:
        challenge_length: How many random bytes a challenge has: 16 at least.
        timeout: How long, in milliseconds, the browser gives the user, and
            how long the options wait for the response: half a minute to ten
            minutes.
        user_verification: Whether the authenticator must verify its user.
        hints: Which kind of authenticator the browser offers first.

    Raises:
        InvalidConfigurationError: When the challenge is too short or the
            timeout out of range.
    """

    challenge_length: int = 32
    timeout: int = DEFAULT_TIMEOUT
    user_verification: UserVerificationRequirement = UserVerificationRequirement.PREFERRED
    hints: tuple[PublicKeyCredentialHint, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a profile no sign-in should run with."""
        refuse_an_unusable_profile("request", self.challenge_length, self.timeout)
