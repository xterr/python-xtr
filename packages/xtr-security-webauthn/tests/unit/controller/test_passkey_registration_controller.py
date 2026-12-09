"""The endpoints a signed-in user registers a passkey at: its options, then its response."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from tests.support.locators import KeyedServiceLocator, OneServiceLocator
from tests.support.passkey_routes import PasskeyRoutes, answered
from tests.support.records import a_credential_record
from xtr_security_webauthn._base64url import decoded_base64url
from xtr_security_webauthn.controller.passkey_registration_controller import (
    PasskeyRegistrationController,
)
from xtr_security_webauthn.event.credential_record_registered_event import (
    CredentialRecordRegisteredEvent,
)
from xtr_security_webauthn.exception import UnsupportedFeatureError

if TYPE_CHECKING:
    from xtr_security_webauthn.enrollment.passkey_registration import PasskeyRegistration
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

pytestmark = pytest.mark.anyio


@final
class _Unsupported:
    """A registration that meets something the package does not accept."""

    async def finish(self, *args: object, **kwargs: object) -> CredentialRecordInterface:
        del args, kwargs
        raise UnsupportedFeatureError("An attestation type this version does not map.")


async def _options(routes: PasskeyRoutes) -> dict[str, object]:
    response = await routes.registration_controller().options_action(
        routes.request(), routes.response()
    )
    status, document = await answered(response)
    assert status == 200
    return document


async def _answered_options(routes: PasskeyRoutes) -> dict[str, object]:
    options = await _options(routes)
    challenge = decoded_base64url(cast("str", options["challenge"]))
    user = cast("dict[str, str]", options["user"])
    handle = decoded_base64url(user["id"])
    assert challenge is not None
    assert handle is not None
    document, _ = routes.authenticator.create(challenge, handle)
    return document


async def _register(routes: PasskeyRoutes, body: object) -> tuple[int, dict[str, object]]:
    response = await routes.registration_controller().result_action(
        routes.request(body), routes.response()
    )
    return await answered(response)


async def test_the_options_name_the_user_and_are_kept_out_of_every_cache() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()

    response = await routes.registration_controller().options_action(
        routes.request(), routes.response()
    )

    status, document = await answered(response)
    assert status == 200
    assert cast("dict[str, object]", document["user"])["name"] == "ada"
    assert "no-store" in response.get_header_line("cache-control")


async def test_a_client_past_the_options_limit_is_told_how_long_to_wait() -> None:
    routes = PasskeyRoutes(limit=1)
    _ = routes.sign_in()
    _ = await _options(routes)

    response = await routes.registration_controller().options_action(
        routes.request(), routes.response()
    )

    status, document = await answered(response)
    assert (status, document["error"]) == (429, "too_many_requests")
    assert response.get_header_line("retry-after") == str(document["retry_after"])


async def test_a_refusal_of_the_guard_is_answered_as_it_is() -> None:
    routes = PasskeyRoutes(firewall=None)

    options = await routes.registration_controller().options_action(
        routes.request(), routes.response()
    )
    result = await routes.registration_controller().result_action(
        routes.request(), routes.response()
    )

    assert (options.get_status_code(), result.get_status_code()) == (404, 404)


async def test_a_passkey_registered_is_answered_as_listed_and_announced() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    credential = await _answered_options(routes)

    status, document = await _register(routes, {"credential": credential, "label": " Laptop "})

    assert (status, document["status"]) == (201, "registered")
    passkey = cast("dict[str, object]", document["passkey"])
    assert (passkey["id"], passkey["label"], passkey["current"]) == (
        credential["id"],
        "Laptop",
        False,
    )
    registered, changed = routes.announcements.events
    assert isinstance(registered, CredentialRecordRegisteredEvent)
    assert registered.get_realm() == "default"
    assert isinstance(changed, FactorChangedEvent)
    assert (changed.get_kind(), changed.get_change(), changed.get_realm()) == (
        "passkey",
        "enrolled",
        "default",
    )


@pytest.mark.parametrize(
    "body",
    [None, [], {"label": "Laptop"}, {"credential": {}, "label": 7}],
)
async def test_a_body_naming_no_credential_is_refused(body: object) -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()

    response = await routes.registration_controller().result_action(
        routes.request(body, raw=b"not json" if body is None else None), routes.response()
    )

    status, document = await answered(response)
    assert (status, document["error"]) == (400, "invalid_request")


@pytest.mark.parametrize("label", ["evil\u202etxt.exe", "zero\u200bwidth", "x" * 65, "  "])
async def test_a_label_breaking_the_rules_is_refused_and_the_options_kept(label: str) -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    credential = await _answered_options(routes)

    status, document = await _register(routes, {"credential": credential, "label": label})

    assert (status, document["error"]) == (422, "invalid_label")
    status, _ = await _register(routes, {"credential": credential})
    assert status == 201


@pytest.mark.parametrize("credential", [{}, "text", {"id": "x", "type": "public-key"}])
async def test_a_credential_that_does_not_read_is_one_generic_refusal(credential: object) -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()

    status, document = await _register(routes, {"credential": credential})

    assert (status, document["error"]) == (422, "invalid_credential")
    assert routes.announcements.events == []


async def test_options_another_user_asked_for_are_refused() -> None:
    routes = PasskeyRoutes()
    routes.user = type(routes.user)("grace")
    _ = routes.sign_in()
    credential = await _answered_options(routes)
    routes.user = type(routes.user)("ada")
    _ = routes.sign_in()

    status, document = await _register(routes, {"credential": credential})

    assert (status, document["error"]) == (422, "invalid_credential")


async def test_a_credential_id_registered_already_is_a_conflict() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    credential = await _answered_options(routes)
    raw_id = decoded_base64url(cast("str", credential["rawId"]))
    assert raw_id is not None
    await routes.records.save_credential_record(
        a_credential_record(raw_id, user_handle=b"\x09" * 32)
    )

    status, document = await _register(routes, {"credential": credential})

    assert (status, document["error"]) == (409, "credential_already_registered")


async def test_a_first_registration_lost_to_another_is_a_conflict() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    first = await _answered_options(routes)
    second = await _answered_options(routes)
    assert (await _register(routes, {"credential": first}))[0] == 201

    status, document = await _register(routes, {"credential": second})

    assert (status, document["error"]) == (409, "registration_conflict")


async def test_something_the_package_does_not_accept_is_the_generic_refusal() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    unsupported = cast("PasskeyRegistration", cast("object", _Unsupported()))
    controller = PasskeyRegistrationController(
        routes.guard(),
        OneServiceLocator(unsupported).as_locator(),
        OneServiceLocator(routes.inventory()).as_locator(),
        KeyedServiceLocator({"main": routes.limiter}).as_locator(),
        routes.announcements.dispatcher,
    )

    response = await controller.result_action(
        routes.request({"credential": await _answered_options(routes)}), routes.response()
    )

    status, document = await answered(response)
    assert (status, document["error"]) == (422, "invalid_credential")
