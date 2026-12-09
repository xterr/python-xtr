"""Pending options of both ceremonies, issued at one instant."""

from __future__ import annotations

import datetime
from typing import Final

from tests.support.ceremonies import CHALLENGE, creation_options
from tests.support.records import a_user_entity
from xtr_security_webauthn.options_storage.options_item import OptionsItem
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)

__all__ = ["ISSUED_AT", "a_login_item", "a_registration_item"]

ISSUED_AT: Final = datetime.datetime(2026, 3, 1, 12, tzinfo=datetime.UTC)


def a_login_item(challenge: bytes = CHALLENGE, *, timeout: int | None = 120_000) -> OptionsItem:
    """Return the item of a usernameless sign-in's options, issued at ``ISSUED_AT``."""
    return OptionsItem.issue(
        PublicKeyCredentialRequestOptions(challenge=challenge, timeout=timeout, rp_id="testserver"),
        "firewall:main:login",
        issued_at=ISSUED_AT,
    )


def a_registration_item() -> OptionsItem:
    """Return the item of a registration's options for Ada, issued at ``ISSUED_AT``."""
    return OptionsItem.issue(
        creation_options(),
        "firewall:main:registration",
        issued_at=ISSUED_AT,
        user_entity=a_user_entity(),
    )
