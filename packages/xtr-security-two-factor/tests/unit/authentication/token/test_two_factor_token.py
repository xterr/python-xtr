"""The token a sign-in holds while its second step is pending."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_security_core.authentication.token.null_token import NullToken
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.exception import InvalidArgumentError
from xtr_security_http.session import SessionTokenSerializer

from tests.support.sign_in import a_first_factor_token, a_user
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.exception import (
    TwoFactorProviderLogicError,
    UnknownTwoFactorProviderError,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface

#: When the pending steps of these tests started.
_STARTED_AT = 1_700_000_000

#: The name a session keeps a pending token's class under.
_KIND = "xtr_security_two_factor.authentication.token.two_factor_token:TwoFactorToken"


def _pending(
    first_factor: TokenInterface | None = None,
    provider_names: Sequence[str] = ("totp", "backup_code"),
) -> TwoFactorToken:
    """Return a pending step over ``first_factor``, waiting on ``provider_names``."""
    wrapped = first_factor if first_factor is not None else a_first_factor_token()
    return TwoFactorToken(wrapped, "main", provider_names, _STARTED_AT)


def _envelope(token: TokenInterface) -> dict[str, object]:
    """Return the envelope a session keeps ``token`` in."""
    return SessionTokenSerializer().encode(token)


def _state(envelope: dict[str, object]) -> dict[str, object]:
    """Return the state an envelope keeps of its token."""
    return cast("dict[str, object]", envelope["state"])


def _round_trip(token: TokenInterface) -> TokenInterface | None:
    """Keep ``token`` the way a session does — through JSON text — and rebuild it."""
    serializer = SessionTokenSerializer()
    kept = cast("object", json.loads(json.dumps(serializer.encode(token))))
    return serializer.decode(kept)


def _rebuilt(token: TokenInterface) -> TwoFactorToken:
    """Return ``token`` kept and rebuilt, failing the test unless it is a pending token."""
    rebuilt = _round_trip(token)
    assert isinstance(rebuilt, TwoFactorToken)
    return rebuilt


# The pending step.


def test_it_grants_no_role_whatever_the_first_factor_fixed() -> None:
    token = _pending(a_first_factor_token(a_user(roles=["ROLE_ADMIN"])))

    assert token.get_role_names() == ()


def test_it_keeps_the_token_the_first_factor_created() -> None:
    first_factor = a_first_factor_token()

    assert _pending(first_factor).get_authenticated_token() is first_factor


def test_it_names_the_firewall_the_step_runs_on() -> None:
    assert _pending().get_firewall_name() == "main"


def test_it_remembers_when_the_step_started() -> None:
    assert _pending().get_started_at() == _STARTED_AT


def test_it_keeps_the_providers_in_the_order_they_are_offered() -> None:
    assert _pending(provider_names=["totp", "email", "backup_code"]).get_two_factor_providers() == (
        "totp",
        "email",
        "backup_code",
    )


def test_the_first_pending_provider_is_the_current_one() -> None:
    assert _pending().get_current_two_factor_provider() == "totp"


def test_preferring_a_provider_puts_it_first_and_keeps_the_others_in_order() -> None:
    token = _pending(provider_names=["totp", "email", "backup_code"])

    token.prefer_two_factor_provider("backup_code")

    assert token.get_two_factor_providers() == ("backup_code", "totp", "email")
    assert token.get_current_two_factor_provider() == "backup_code"


def test_preferring_a_provider_it_does_not_wait_on_is_refused() -> None:
    token = _pending()

    with pytest.raises(UnknownTwoFactorProviderError) as raised:
        token.prefer_two_factor_provider("sms")

    assert raised.value.provider_name == "sms"
    assert token.get_two_factor_providers() == ("totp", "backup_code")


def test_a_provider_is_not_prepared_until_it_is_said_to_be() -> None:
    token = _pending()

    assert not token.is_two_factor_provider_prepared("totp")

    token.set_two_factor_provider_prepared("totp")

    assert token.is_two_factor_provider_prepared("totp")
    assert not token.is_two_factor_provider_prepared("backup_code")


def test_completing_a_prepared_provider_takes_it_off_the_pending_ones() -> None:
    token = _pending()
    token.set_two_factor_provider_prepared("totp")

    token.set_two_factor_provider_complete("totp")

    assert token.get_two_factor_providers() == ("backup_code",)
    assert token.get_current_two_factor_provider() == "backup_code"
    assert not token.all_two_factor_providers_authenticated()


def test_completing_a_provider_that_was_never_prepared_is_refused() -> None:
    token = _pending()

    with pytest.raises(TwoFactorProviderLogicError, match='"totp"'):
        token.set_two_factor_provider_complete("totp")

    assert token.get_two_factor_providers() == ("totp", "backup_code")


def test_completing_a_provider_it_does_not_wait_on_is_refused() -> None:
    token = _pending()
    token.set_two_factor_provider_prepared("sms")

    with pytest.raises(UnknownTwoFactorProviderError, match='"sms"'):
        token.set_two_factor_provider_complete("sms")


def test_the_step_is_done_once_the_last_provider_completes() -> None:
    token = _pending(provider_names=["totp"])
    token.set_two_factor_provider_prepared("totp")

    token.set_two_factor_provider_complete("totp")

    assert token.all_two_factor_providers_authenticated()
    assert token.get_current_two_factor_provider() is None


def test_a_first_factor_token_carrying_no_user_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="carries a user"):
        _ = TwoFactorToken(NullToken(), "main", ["totp"], _STARTED_AT)


def test_an_empty_firewall_name_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="firewall_name"):
        _ = TwoFactorToken(a_first_factor_token(), "", ["totp"], _STARTED_AT)


def test_a_provider_named_twice_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="once"):
        _ = _pending(provider_names=["totp", "totp"])


def test_a_provider_named_by_the_empty_string_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="empty"):
        _ = _pending(provider_names=["totp", ""])


# What it hands on to the token it wraps.


def test_its_user_is_the_one_the_wrapped_token_carries() -> None:
    first_factor = a_first_factor_token(a_user("bob"))
    token = _pending(first_factor)

    assert token.get_user() is first_factor.get_user()
    assert token.get_user_identifier() == "bob"


def test_setting_its_user_sets_the_user_of_the_token_the_sign_in_ends_with() -> None:
    first_factor = a_first_factor_token()
    token = _pending(first_factor)
    reloaded = a_user()

    token.set_user(reloaded)

    assert first_factor.get_user() is reloaded
    assert token.get_user() is reloaded


def test_its_proofs_are_the_ones_the_wrapped_token_records() -> None:
    first_factor = a_first_factor_token()
    first_factor.set_authentication_proofs({"pwd": _STARTED_AT})

    assert dict(_pending(first_factor).get_authentication_proofs()) == {"pwd": _STARTED_AT}


def test_proofs_recorded_on_it_land_on_the_wrapped_token() -> None:
    first_factor = a_first_factor_token()
    token = _pending(first_factor)

    token.set_authentication_proofs({"pwd": _STARTED_AT, "otp": _STARTED_AT + 30})

    assert dict(first_factor.get_authentication_proofs()) == {
        "pwd": _STARTED_AT,
        "otp": _STARTED_AT + 30,
    }


def test_its_attributes_are_its_own() -> None:
    first_factor = a_first_factor_token()
    first_factor.set_attribute("oidc_sid", "sid-1")
    token = _pending(first_factor)

    token.set_attribute("remember_me", "deferred")

    assert dict(token.get_attributes()) == {"remember_me": "deferred"}
    assert not first_factor.has_attribute("remember_me")


def test_the_proofs_are_not_among_its_attributes() -> None:
    first_factor = a_first_factor_token()
    token = _pending(first_factor)
    token.set_authentication_proofs({"pwd": _STARTED_AT})

    assert not token.has_attribute("auth_proofs")
    assert first_factor.has_attribute("auth_proofs")


# What a session keeps of it.


def test_a_session_keeps_it_with_the_wrapped_token_nested_as_any_token() -> None:
    token = _pending()
    token.set_two_factor_provider_prepared("totp")
    token.set_attribute("remember_me", "deferred")

    envelope = _envelope(token)

    assert envelope["kind"] == _KIND
    assert _state(envelope) == {
        "roles": [],
        "attributes": {"remember_me": "deferred"},
        "authenticated_token": _envelope(token.get_authenticated_token()),
        "firewall": "main",
        "providers": ["totp", "backup_code"],
        "prepared": ["totp"],
        "started_at": _STARTED_AT,
    }


def test_the_user_is_kept_beside_the_state_and_inside_the_wrapped_token_alike() -> None:
    envelope = _envelope(_pending())

    nested = cast("dict[str, object]", _state(envelope)["authenticated_token"])

    assert envelope["user"] is not None
    assert nested["user"] == envelope["user"]


def test_it_is_rebuilt_from_a_session_with_everything_it_carried() -> None:
    first_factor = a_first_factor_token(a_user("bob", ["ROLE_ADMIN"]))
    first_factor.set_authentication_proofs({"pwd": _STARTED_AT})
    token = _pending(first_factor, ["totp", "email", "backup_code"])
    token.prefer_two_factor_provider("email")
    token.set_two_factor_provider_prepared("email")
    token.set_attribute("remember_me", "deferred")

    rebuilt = _rebuilt(token)

    assert rebuilt.get_firewall_name() == "main"
    assert rebuilt.get_two_factor_providers() == ("email", "totp", "backup_code")
    assert rebuilt.is_two_factor_provider_prepared("email")
    assert not rebuilt.is_two_factor_provider_prepared("totp")
    assert rebuilt.get_started_at() == _STARTED_AT
    assert dict(rebuilt.get_attributes()) == {"remember_me": "deferred"}
    assert rebuilt.get_role_names() == ()
    assert rebuilt.get_user_identifier() == "bob"
    assert dict(rebuilt.get_authentication_proofs()) == {"pwd": _STARTED_AT}


def test_the_wrapped_token_is_rebuilt_as_its_own_class_with_its_roles() -> None:
    rebuilt = _rebuilt(_pending(a_first_factor_token(a_user(roles=["ROLE_ADMIN"]))))

    wrapped = rebuilt.get_authenticated_token()
    assert type(wrapped) is UsernamePasswordToken
    assert wrapped.get_role_names() == ("ROLE_ADMIN",)


def test_the_rebuilt_token_and_the_token_it_wraps_share_one_user() -> None:
    rebuilt = _rebuilt(_pending())

    assert rebuilt.get_user() is not None
    assert rebuilt.get_user() is rebuilt.get_authenticated_token().get_user()


def test_the_user_kept_beside_the_state_reaches_a_wrapped_token_that_kept_none() -> None:
    envelope = _envelope(_pending(a_first_factor_token(a_user("bob"))))
    nested = cast("dict[str, object]", _state(envelope)["authenticated_token"])
    kept = {
        **envelope,
        "state": {**_state(envelope), "authenticated_token": {**nested, "user": None}},
    }

    rebuilt = SessionTokenSerializer().decode(kept)

    assert isinstance(rebuilt, TwoFactorToken)
    assert rebuilt.get_authenticated_token().get_user_identifier() == "bob"


def test_a_session_that_kept_no_user_at_all_holds_no_pending_token() -> None:
    envelope = _envelope(_pending())
    nested = cast("dict[str, object]", _state(envelope)["authenticated_token"])
    kept = {
        **envelope,
        "user": None,
        "state": {**_state(envelope), "authenticated_token": {**nested, "user": None}},
    }

    assert SessionTokenSerializer().decode(kept) is None


def _with_state(**fields: object) -> dict[str, object]:
    """Return the envelope of a pending token, its state's ``fields`` replaced."""
    envelope = _envelope(_pending())
    return {**envelope, "state": {**_state(envelope), **fields}}


def _without_state(name: str) -> dict[str, object]:
    """Return the envelope of a pending token, its state's ``name`` left out."""
    envelope = _envelope(_pending())
    state = {key: value for key, value in _state(envelope).items() if key != name}
    return {**envelope, "state": state}


def _wrapped_of_unknown_kind() -> dict[str, object]:
    """Return a pending token's envelope whose wrapped token names a class nothing loaded."""
    envelope = _envelope(_pending())
    nested = cast("dict[str, object]", _state(envelope)["authenticated_token"])
    return _with_state(authenticated_token={**nested, "kind": "xtr_nowhere:Token"})


@pytest.mark.parametrize(
    "envelope",
    [
        _without_state("authenticated_token"),
        _with_state(authenticated_token="a token"),
        _wrapped_of_unknown_kind(),
        _without_state("firewall"),
        _with_state(firewall=""),
        _with_state(firewall=7),
        _with_state(providers="totp"),
        _with_state(providers=["totp", 7]),
        _with_state(providers=["totp", "totp"]),
        _with_state(providers=["totp", ""]),
        _with_state(prepared="totp"),
        _with_state(prepared=[None]),
        _without_state("started_at"),
        _with_state(started_at="1700000000"),
        _with_state(started_at=True),
        _with_state(started_at=1_700_000_000.5),
        _with_state(roles=["ROLE_USER"]),
        _without_state("roles"),
        _with_state(attributes=["use_remember_me"]),
    ],
    ids=[
        "no-wrapped-token",
        "wrapped-token-no-envelope",
        "wrapped-token-that-cannot-be-rebuilt",
        "no-firewall",
        "empty-firewall",
        "firewall-no-string",
        "providers-no-list",
        "provider-no-string",
        "provider-named-twice",
        "provider-named-empty",
        "prepared-no-list",
        "prepared-no-string",
        "no-start",
        "start-as-text",
        "start-as-a-flag",
        "start-not-whole",
        "roles-granted",
        "no-roles",
        "attributes-no-object",
    ],
)
def test_a_state_that_does_not_rebuild_a_pending_step_is_no_token(
    envelope: dict[str, object],
) -> None:
    assert SessionTokenSerializer().decode(envelope) is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("authenticated_token", None),
        ("firewall", None),
        ("providers", None),
        ("prepared", None),
        ("started_at", None),
        ("roles", ["ROLE_USER"]),
        ("attributes", None),
    ],
)
def test_a_malformed_state_is_refused_naming_the_field(field: str, value: object) -> None:
    serializer = SessionTokenSerializer()
    state = {**_pending().to_session(serializer.encode), field: value}

    with pytest.raises(InvalidArgumentError, match=f'"{field}"'):
        _ = TwoFactorToken.from_session(state, a_user(), serializer.decode)


def test_attributes_keyed_by_anything_but_text_are_refused() -> None:
    serializer = SessionTokenSerializer()
    state = {**_pending().to_session(serializer.encode), "attributes": {1: "one"}}

    with pytest.raises(InvalidArgumentError, match='"attributes"'):
        _ = TwoFactorToken.from_session(state, a_user(), serializer.decode)
