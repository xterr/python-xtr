"""The two ceremonies, their steps in WebAuthn's order, over one configuration."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from ._assertion_signature_verifier import AssertionSignatureVerifier
from .ceremony_step_manager import CeremonyStepManager
from .check_algorithm import CheckAlgorithm
from .check_allowed_credential_list import CheckAllowedCredentialList
from .check_allowed_origins import CheckAllowedOrigins
from .check_attestation_format_is_known_and_valid import CheckAttestationFormatIsKnownAndValid
from .check_attestation_trust import CheckAttestationTrust
from .check_backup_bits_are_consistent import CheckBackupBitsAreConsistent
from .check_backup_eligibility_is_unchanged import CheckBackupEligibilityIsUnchanged
from .check_challenge import CheckChallenge
from .check_client_data_collector_type import CheckClientDataCollectorType
from .check_counter import CheckCounter
from .check_credential_id import CheckCredentialId
from .check_credential_id_matches_attested_data import CheckCredentialIdMatchesAttestedData
from .check_extensions import CheckExtensions
from .check_has_attested_credential_data import CheckHasAttestedCredentialData
from .check_relying_party_id_hash import CheckRelyingPartyIdHash
from .check_signature import CheckSignature
from .check_top_origin import CheckTopOrigin
from .check_user_handle import CheckUserHandle
from .check_user_verification import CheckUserVerification
from .check_user_was_present import CheckUserWasPresent

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_clock import ClockInterface

    from xtr_security_webauthn.attestation_statement.attestation_statement_support_manager import (
        AttestationStatementSupportManager,
    )
    from xtr_security_webauthn.counter.counter_checker_interface import CounterCheckerInterface
    from xtr_security_webauthn.extension.extension_output_checker_interface import (
        ExtensionOutputCheckerInterface,
    )

    from .ceremony_step_interface import CeremonyStepInterface
    from .top_origin_validator_interface import TopOriginValidatorInterface

__all__ = ["CeremonyStepManagerFactory"]


@final
class CeremonyStepManagerFactory:
    """Builds the registration and the sign-in ceremonies over one configuration.

    The steps run in the order WebAuthn lists them (Level 3, sections 7.1 and
    7.2). Both ceremonies share the checks of the client data and the
    authenticator data; a registration then checks the new key and its
    attestation, a sign-in the credential, its user, its signature and its
    counter. Everything a step weighs against — the origins, the top-origin
    validator, the attestation formats, the trust anchors, the counter
    checker — is the configuration handed here.
    """

    __slots__ = (
        "_allow_subdomains",
        "_allowed_origins",
        "_attestation_statement_supports",
        "_clock",
        "_counter_checker",
        "_extension_output_checkers",
        "_signature_verifier",
        "_top_origin_validator",
        "_trust_anchors",
    )

    def __init__(  # noqa: PLR0913 -- one parameter per part of the configuration a step weighs against
        self,
        *,
        allowed_origins: Sequence[str] = (),
        allow_subdomains: bool = False,
        top_origin_validator: TopOriginValidatorInterface | None = None,
        attestation_statement_supports: AttestationStatementSupportManager | None = None,
        trust_anchors: Sequence[bytes] = (),
        counter_checker: CounterCheckerInterface | None = None,
        extension_output_checkers: Sequence[ExtensionOutputCheckerInterface] = (),
        signature_verifier: AssertionSignatureVerifier | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Build ceremonies over this configuration.

        Args:
            allowed_origins: The origins a ceremony may run on; empty allows
                ``https://`` followed by the relying party id.
            allow_subdomains: Whether a subdomain of an allowed origin passes.
            top_origin_validator: Accepts the top-level pages a cross-origin
                ceremony may run in; none refuses every such ceremony.
            attestation_statement_supports: The attestation formats accepted;
                by default every one the package verifies.
            trust_anchors: The root certificates, DER, an attestation is
                trusted under.
            counter_checker: Weighs a sign-in's signature counter; by default
                a counter that did not rise is refused.
            extension_output_checkers: Check the extension outputs.
            signature_verifier: Checks a sign-in's signature; the one the
                passkey sign-in's early check uses too.
            clock: The reader of the current instant, for certificate validity.
                Defaults to the system clock.
        """
        self._allowed_origins: tuple[str, ...] = tuple(allowed_origins)
        self._allow_subdomains: bool = allow_subdomains
        self._top_origin_validator: TopOriginValidatorInterface | None = top_origin_validator
        self._attestation_statement_supports: AttestationStatementSupportManager | None = (
            attestation_statement_supports
        )
        self._trust_anchors: tuple[bytes, ...] = tuple(trust_anchors)
        self._counter_checker: CounterCheckerInterface | None = counter_checker
        self._extension_output_checkers: tuple[ExtensionOutputCheckerInterface, ...] = tuple(
            extension_output_checkers
        )
        self._signature_verifier: AssertionSignatureVerifier = (
            signature_verifier if signature_verifier is not None else AssertionSignatureVerifier()
        )
        self._clock: ClockInterface | None = clock

    def creation_ceremony(self) -> CeremonyStepManager:
        """Return the registration ceremony: WebAuthn's section 7.1, in order."""
        return self._manager(
            (
                *self._shared_steps(),
                CheckAlgorithm(),
                CheckHasAttestedCredentialData(),
                CheckCredentialIdMatchesAttestedData(),
                CheckAttestationFormatIsKnownAndValid(self._attestation_statement_supports),
                CheckAttestationTrust(self._trust_anchors, self._clock),
                CheckCredentialId(),
                CheckExtensions(self._extension_output_checkers),
            )
        )

    def request_ceremony(self) -> CeremonyStepManager:
        """Return the sign-in ceremony: WebAuthn's section 7.2, in order."""
        return self._manager(
            (
                CheckAllowedCredentialList(),
                CheckUserHandle(),
                *self._shared_steps(),
                CheckExtensions(self._extension_output_checkers),
                CheckSignature(self._signature_verifier),
                CheckBackupEligibilityIsUnchanged(),
                CheckCounter(self._counter_checker),
            )
        )

    def _shared_steps(self) -> tuple[CeremonyStepInterface, ...]:
        """Return the checks both ceremonies make of the client and the authenticator data."""
        return (
            CheckClientDataCollectorType(),
            CheckChallenge(),
            CheckAllowedOrigins(),
            CheckTopOrigin(self._top_origin_validator),
            CheckRelyingPartyIdHash(),
            CheckUserWasPresent(),
            CheckUserVerification(),
            CheckBackupBitsAreConsistent(),
        )

    def _manager(self, steps: tuple[CeremonyStepInterface, ...]) -> CeremonyStepManager:
        """Return a manager running ``steps`` against the configured origins."""
        return CeremonyStepManager(
            steps, allowed_origins=self._allowed_origins, allow_subdomains=self._allow_subdomains
        )
