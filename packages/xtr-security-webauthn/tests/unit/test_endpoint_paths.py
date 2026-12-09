"""Where each passkey route lives by default, and what it is called."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._endpoint_paths import (
    LIST_PATH,
    REGISTRATION_OPTIONS_PATH,
    REGISTRATION_RESULT_PATH,
    REMOVE_PATH,
    RENAME_PATH,
    ROUTE_NAMES,
)


def test_every_route_is_named() -> None:
    paths = {LIST_PATH, REGISTRATION_OPTIONS_PATH, REGISTRATION_RESULT_PATH}

    assert set(ROUTE_NAMES) == paths | {RENAME_PATH, REMOVE_PATH}


def test_the_names_cannot_be_changed_by_a_reader() -> None:
    with pytest.raises(TypeError):
        ROUTE_NAMES[LIST_PATH] = "another"  # pyright: ignore[reportIndexIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point


def test_every_name_belongs_to_the_passkey_routes() -> None:
    assert all(name.startswith("webauthn_") for name in ROUTE_NAMES.values())


def test_no_two_routes_share_a_name() -> None:
    assert len(set(ROUTE_NAMES.values())) == len(ROUTE_NAMES)


def test_every_route_lives_under_the_passkeys_page() -> None:
    assert all(path.startswith("/account/passkeys/") for path in ROUTE_NAMES)


def test_the_list_lives_beside_the_passkeys_page_never_at_it() -> None:
    # The application renders its passkeys page at /account/passkeys.
    assert LIST_PATH == "/account/passkeys/list"
    assert ROUTE_NAMES[LIST_PATH] == "webauthn_passkey_list"
    assert "/account/passkeys" not in ROUTE_NAMES
