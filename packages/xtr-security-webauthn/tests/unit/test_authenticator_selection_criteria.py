"""Which authenticators a registration asks the browser for."""

from __future__ import annotations

from xtr_security_webauthn.authenticator_attachment import AuthenticatorAttachment
from xtr_security_webauthn.authenticator_selection_criteria import AuthenticatorSelectionCriteria
from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement


def test_by_default_it_asks_only_for_user_verification_where_possible() -> None:
    assert AuthenticatorSelectionCriteria().to_json() == {
        "requireResidentKey": False,
        "userVerification": "preferred",
    }


def test_a_required_resident_key_is_also_written_the_older_way() -> None:
    criteria = AuthenticatorSelectionCriteria(
        authenticator_attachment=AuthenticatorAttachment.PLATFORM,
        resident_key=ResidentKeyRequirement.REQUIRED,
        user_verification=UserVerificationRequirement.REQUIRED,
    )

    assert criteria.to_json() == {
        "authenticatorAttachment": "platform",
        "residentKey": "required",
        "requireResidentKey": True,
        "userVerification": "required",
    }


def test_what_it_writes_reads_back() -> None:
    criteria = AuthenticatorSelectionCriteria(
        authenticator_attachment=AuthenticatorAttachment.CROSS_PLATFORM,
        resident_key=ResidentKeyRequirement.PREFERRED,
        user_verification=UserVerificationRequirement.DISCOURAGED,
    )

    assert AuthenticatorSelectionCriteria.from_json(criteria.to_json()) == criteria


def test_an_empty_document_reads_as_the_defaults() -> None:
    assert AuthenticatorSelectionCriteria.from_json({}) == AuthenticatorSelectionCriteria()
