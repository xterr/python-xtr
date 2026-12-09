"""The endpoints a signed-in user lists, renames and removes their passkeys at."""

from __future__ import annotations

import unicodedata
from typing import cast

import pytest
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from tests.support.passkey_routes import PasskeyRoutes, answered
from tests.support.records import CREDENTIAL_ID, a_credential_record, a_user_entity
from tests.unit.options_storage._items import a_login_item
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.event.credential_record_removed_event import (
    CredentialRecordRemovedEvent,
)

pytestmark = pytest.mark.anyio

_OTHER_ID = b"\xbb" * 16


async def _holding(routes: PasskeyRoutes, *credential_ids: bytes) -> PasskeyRoutes:
    assert await routes.entities.save_user_entity(a_user_entity())
    for credential_id in credential_ids:
        await routes.records.save_credential_record(a_credential_record(credential_id))
    return routes


async def _act(routes: PasskeyRoutes, action: str, body: object) -> tuple[int, dict[str, object]]:
    controller = routes.passkey_controller()
    acting = controller.rename_action if action == "rename_action" else controller.remove_action
    response = await acting(routes.request(body), routes.response())
    return await answered(response)


# Listed


async def test_the_list_answers_the_passkeys_this_sign_in_used_marked() -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    _ = routes.sign_in(credential_id=CREDENTIAL_ID)

    response = await routes.passkey_controller().list_action(
        routes.request(method="GET", media_type="text/plain"), routes.response()
    )

    status, document = await answered(response)
    assert status == 200
    passkeys = cast("list[dict[str, object]]", document["passkeys"])
    assert [(entry["id"], entry["current"]) for entry in passkeys] == [
        (base64url(CREDENTIAL_ID), True)
    ]
    assert document["signal"] is not None
    assert "no-store" in response.get_header_line("cache-control")


async def test_the_list_is_no_route_of_a_firewall_without_passkeys() -> None:
    routes = PasskeyRoutes(firewall=None)

    response = await routes.passkey_controller().list_action(routes.request(), routes.response())

    assert response.get_status_code() == 404


async def test_the_list_denies_a_remembered_sign_in() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in(remembered=True)

    with pytest.raises(AccessDeniedError):
        _ = await routes.passkey_controller().list_action(routes.request(), routes.response())


# Renamed


async def test_a_passkey_is_renamed_its_label_stored_composed_and_nothing_announced() -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    _ = routes.sign_in()
    decomposed = unicodedata.normalize("NFD", "Café")

    status, document = await _act(
        routes, "rename_action", {"credential_id": base64url(CREDENTIAL_ID), "label": decomposed}
    )

    assert (status, document) == (200, {"status": "renamed"})
    stored = await routes.records.find_one_by_credential_id(CREDENTIAL_ID)
    assert stored is not None
    assert stored.get_label() == unicodedata.normalize("NFC", "Café")
    assert routes.announcements.events == []


@pytest.mark.parametrize("label", ["bell\u0007", "evil\u202etxt", "zero\u200bwidth", "x" * 65])
async def test_a_label_breaking_the_rules_is_refused(label: str) -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    _ = routes.sign_in()

    status, document = await _act(
        routes, "rename_action", {"credential_id": base64url(CREDENTIAL_ID), "label": label}
    )

    assert (status, document["error"]) == (422, "invalid_label")


@pytest.mark.parametrize("credential_id", [base64url(_OTHER_ID), "not base64url!"])
async def test_another_user_s_passkey_and_an_unknown_id_are_one_answer(
    credential_id: str,
) -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    await routes.records.save_credential_record(
        a_credential_record(_OTHER_ID, user_handle=b"\x09" * 32, label="theirs")
    )
    _ = routes.sign_in()

    renamed = await _act(routes, "rename_action", {"credential_id": credential_id, "label": "X"})
    removed = await _act(routes, "remove_action", {"credential_id": credential_id})

    assert renamed[0] == removed[0] == 404
    assert renamed[1]["error"] == removed[1]["error"] == "credential_not_found"
    stored = await routes.records.find_one_by_credential_id(_OTHER_ID)
    assert stored is not None
    assert stored.get_label() == "theirs"


@pytest.mark.parametrize("body", [{}, {"credential_id": 7, "label": "X"}, {"credential_id": "x"}])
async def test_a_rename_naming_no_passkey_or_label_is_refused(body: object) -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    _ = routes.sign_in()

    status, document = await _act(routes, "rename_action", body)

    assert (status, document["error"]) == (400, "invalid_request")


# Removed


async def test_a_passkey_beside_another_is_removed_announced_and_the_ceremonies_dropped() -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID, _OTHER_ID)
    _ = routes.sign_in()
    await routes.storage.store(routes.request(), a_login_item())

    status, document = await _act(
        routes, "remove_action", {"credential_id": base64url(CREDENTIAL_ID)}
    )

    assert (status, document) == (200, {"status": "removed", "last_passkey": False})
    assert await routes.records.find_one_by_credential_id(CREDENTIAL_ID) is None
    assert await routes.storage.take(routes.request(), a_login_item().options.challenge) is None
    removed, changed = routes.announcements.events
    assert isinstance(removed, CredentialRecordRemovedEvent)
    assert removed.is_last_passkey() is False
    assert isinstance(changed, FactorChangedEvent)
    assert (changed.get_kind(), changed.get_change()) == ("passkey", "removed")


async def test_the_last_passkey_of_a_user_without_a_password_is_kept() -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    _ = routes.sign_in()

    status, document = await _act(
        routes, "remove_action", {"credential_id": base64url(CREDENTIAL_ID)}
    )

    assert (status, document["error"]) == (409, "last_sign_in_method")
    assert await routes.records.find_one_by_credential_id(CREDENTIAL_ID) is not None
    assert routes.announcements.events == []


async def test_the_last_passkey_of_a_user_with_a_password_is_removed_and_said_last() -> None:
    routes = await _holding(PasskeyRoutes(password="hashed"), CREDENTIAL_ID)
    _ = routes.sign_in()

    status, document = await _act(
        routes, "remove_action", {"credential_id": base64url(CREDENTIAL_ID)}
    )

    assert (status, document) == (200, {"status": "removed", "last_passkey": True})


@pytest.mark.parametrize("body", [{}, {"credential_id": 7}])
async def test_a_removal_naming_no_passkey_is_refused(body: object) -> None:
    routes = await _holding(PasskeyRoutes(), CREDENTIAL_ID)
    _ = routes.sign_in()

    status, document = await _act(routes, "remove_action", body)

    assert (status, document["error"]) == (400, "invalid_request")


async def test_a_refusal_of_the_guard_is_answered_as_it_is() -> None:
    routes = PasskeyRoutes(firewall=None)

    renamed = await _act(routes, "rename_action", {})
    removed = await _act(routes, "remove_action", {})

    assert (renamed[0], removed[0]) == (404, 404)
