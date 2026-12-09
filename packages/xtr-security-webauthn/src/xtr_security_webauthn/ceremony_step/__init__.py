"""Every step of the two WebAuthn ceremonies, one class each, run in WebAuthn's order.

A :class:`CeremonyStepInterface` checks one thing over a :class:`CeremonyContext`
— the response read once, the options, the stored record, the configured
origins — and refuses or records. A :class:`CeremonyStepManager` runs a
ceremony's steps in order; a :class:`CeremonyStepManagerFactory` builds the
registration and the sign-in ceremonies over one configuration.

Both ceremonies check the client data and the authenticator data:
:class:`CheckClientDataCollectorType`, :class:`CheckChallenge`,
:class:`CheckAllowedOrigins`, :class:`CheckTopOrigin` (over a
:class:`TopOriginValidatorInterface` such as :class:`HostTopOriginValidator`),
:class:`CheckRelyingPartyIdHash`, :class:`CheckUserWasPresent`,
:class:`CheckUserVerification`, :class:`CheckBackupBitsAreConsistent` and
:class:`CheckExtensions`. A registration then checks the new key and its
attestation — :class:`CheckAlgorithm`, :class:`CheckHasAttestedCredentialData`,
:class:`CheckCredentialIdMatchesAttestedData`,
:class:`CheckAttestationFormatIsKnownAndValid`, :class:`CheckAttestationTrust`,
:class:`CheckCredentialId` — and a sign-in the credential and its user —
:class:`CheckAllowedCredentialList`, :class:`CheckUserHandle`,
:class:`CheckSignature`, :class:`CheckBackupEligibilityIsUnchanged`,
:class:`CheckCounter`.
"""

from __future__ import annotations

from .ceremony_context import CeremonyContext
from .ceremony_step_interface import CeremonyStepInterface
from .ceremony_step_manager import CeremonyStepManager
from .ceremony_step_manager_factory import CeremonyStepManagerFactory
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
from .host_top_origin_validator import HostTopOriginValidator
from .top_origin_validator_interface import TopOriginValidatorInterface

__all__ = [
    "CeremonyContext",
    "CeremonyStepInterface",
    "CeremonyStepManager",
    "CeremonyStepManagerFactory",
    "CheckAlgorithm",
    "CheckAllowedCredentialList",
    "CheckAllowedOrigins",
    "CheckAttestationFormatIsKnownAndValid",
    "CheckAttestationTrust",
    "CheckBackupBitsAreConsistent",
    "CheckBackupEligibilityIsUnchanged",
    "CheckChallenge",
    "CheckClientDataCollectorType",
    "CheckCounter",
    "CheckCredentialId",
    "CheckCredentialIdMatchesAttestedData",
    "CheckExtensions",
    "CheckHasAttestedCredentialData",
    "CheckRelyingPartyIdHash",
    "CheckSignature",
    "CheckTopOrigin",
    "CheckUserHandle",
    "CheckUserVerification",
    "CheckUserWasPresent",
    "HostTopOriginValidator",
    "TopOriginValidatorInterface",
]
