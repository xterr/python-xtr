"""How a registration's options are made: one named profile."""

from __future__ import annotations

# The kernel reads a configuration's annotations at runtime, so the value types
# cannot hide under TYPE_CHECKING.
from dataclasses import dataclass

from xtr_security_webauthn._cose_public_key import BUILDABLE_ALGORITHMS
from xtr_security_webauthn._timeouts import DEFAULT_TIMEOUT
from xtr_security_webauthn.attestation_conveyance_preference import AttestationConveyancePreference
from xtr_security_webauthn.authenticator_attachment import (  # noqa: TC001 -- read at runtime by the kernel
    AuthenticatorAttachment,
)
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.public_key_credential_hint import (  # noqa: TC001 -- read at runtime by the kernel
    PublicKeyCredentialHint,
)
from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

from ._profile_checks import refuse_an_unusable_profile

__all__ = ["CreationProfileConfig"]


@dataclass(frozen=True, slots=True)
class CreationProfileConfig:
    """What a registration asks the browser for, under one name a firewall picks it by.

    The default asks for a passkey — a credential the authenticator keeps, so
    a later sign-in needs no username — preferring that the authenticator
    verify its user, wanting no attestation, and offering Ed25519, P-256 and
    RSA keys, the three every authenticator makes one of. Whether the passkey
    is kept is always asked too (``credProps``): the record stores the answer.

    With ``attestation="none"`` no passkey proves it lives in hardware: a
    deployment wanting that proof asks ``"direct"`` and configures the trust
    anchors its authenticators' attestations chain to.

    Attributes:
        challenge_length: How many random bytes a challenge has: 16 at least.
        timeout: How long, in milliseconds, the browser gives the user, and
            how long the options wait for the response: half a minute to ten
            minutes.
        resident_key: Whether the authenticator must keep the credential.
        user_verification: Whether the authenticator must verify its user.
        attestation: What proof of the authenticator's make is asked for.
        algorithms: The COSE algorithms offered, in the order preferred.
        authenticator_attachment: Which kind of authenticator may answer;
            ``None`` lets any.
        hints: Which kind of authenticator the browser offers first.

    Raises:
        InvalidConfigurationError: When the challenge is too short, the
            timeout out of range, no algorithm is offered, or one is offered
            that no key is built for — a key of it would be refused at
            registration whatever the authenticator did.
    """

    challenge_length: int = 32
    timeout: int = DEFAULT_TIMEOUT
    resident_key: ResidentKeyRequirement = ResidentKeyRequirement.REQUIRED
    user_verification: UserVerificationRequirement = UserVerificationRequirement.PREFERRED
    attestation: AttestationConveyancePreference = AttestationConveyancePreference.NONE
    algorithms: tuple[int, ...] = (-8, -7, -257)
    authenticator_attachment: AuthenticatorAttachment | None = None
    hints: tuple[PublicKeyCredentialHint, ...] = ()

    def __post_init__(self) -> None:
        """Refuse a profile no registration should run with."""
        refuse_an_unusable_profile("creation", self.challenge_length, self.timeout)
        if not self.algorithms:
            raise InvalidConfigurationError(
                'The setting "algorithms" of a creation profile offers none; a registration '
                "offers at least one."
            )
        unbuildable = [
            algorithm for algorithm in self.algorithms if algorithm not in BUILDABLE_ALGORITHMS
        ]
        if unbuildable:
            raise InvalidConfigurationError(
                f'The setting "algorithms" of a creation profile offers {unbuildable}, which no '
                f"key is built for; offer only {sorted(BUILDABLE_ALGORITHMS)}."
            )
