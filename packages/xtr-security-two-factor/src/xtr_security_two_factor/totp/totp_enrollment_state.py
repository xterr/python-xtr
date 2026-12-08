"""What beginning an authenticator-app enrolment hands back, once."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import final

__all__ = ["TotpEnrollmentState"]


@final
@dataclass(frozen=True, slots=True)
class TotpEnrollmentState:
    """The secret a new enrolment was given, as the user enters it into the app.

    Handed back once, by the call that drew the secret: it is stored encrypted,
    and nothing reads it back in the clear for anyone. Show it — the URI as a
    QR code the application draws, the secret as text for an app that is typed
    into — and let it go; both are kept out of the text form.

    Attributes:
        provisioning_uri: The ``otpauth://`` URI enrolling the app.
        secret: The secret in base32, unpadded — what an app asks for when the
            URI cannot be scanned.
    """

    provisioning_uri: str = field(repr=False)
    secret: str = field(repr=False)
