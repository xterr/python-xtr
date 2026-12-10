"""What a passkey page is rendered from."""

from __future__ import annotations

from xtr_security_webauthn.decorator import PasskeyManagementContext


def test_a_page_of_no_passkeys_shows_none_and_links_nowhere() -> None:
    context = PasskeyManagementContext()

    assert (context.passkeys, context.signal, dict(context.paths)) == ((), None, {})
