"""Telling which requests a pending sign-in may make before its second step is done."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_http.access_map_interface import AccessMapInterface
from xtr_security_http.http_utils import HttpUtils

from tests.support.decisions import an_access_map
from tests.support.sign_in import a_request
from xtr_security_two_factor.authorization.two_factor_access_decider import TwoFactorAccessDecider

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

pytestmark = pytest.mark.anyio


@final
class _AskingOfEveryPath(AccessMapInterface):
    """An access map of the application's own, asking every path for the same attributes."""

    def __init__(self, *attributes: str) -> None:
        self._attributes = attributes

    @override
    async def get_patterns(
        self,
        request: ServerRequestInterface,
    ) -> tuple[tuple[str, ...], str | None]:
        del request
        return self._attributes, None


def _decider(
    access_map: AccessMapInterface | None = None,
    *,
    logout_path: str | None = "/logout",
) -> TwoFactorAccessDecider:
    return TwoFactorAccessDecider(
        access_map if access_map is not None else an_access_map(),
        HttpUtils(HttpFactory()),
        logout_path=logout_path,
    )


async def test_a_public_path_is_open_to_a_pending_sign_in() -> None:
    assert await _decider().is_accessible(a_request("/login"))


async def test_the_second_steps_own_paths_are_open_to_it() -> None:
    assert await _decider().is_accessible(a_request("/2fa_check"))


async def test_a_path_open_to_anyone_signed_in_waits_for_the_second_factor() -> None:
    assert not await _decider().is_accessible(a_request("/inbox"))


async def test_a_path_needing_a_finished_sign_in_waits_for_the_second_factor() -> None:
    assert not await _decider().is_accessible(a_request("/account"))


async def test_a_path_needing_a_role_waits_for_the_second_factor() -> None:
    assert not await _decider().is_accessible(a_request("/admin"))


async def test_a_path_no_rule_names_waits_for_the_second_factor() -> None:
    decider = _decider(an_access_map([("^/login", "PUBLIC_ACCESS")]))

    assert not await decider.is_accessible(a_request("/inbox"))


async def test_a_rule_asking_more_than_the_steps_own_attribute_waits() -> None:
    decider = _decider(_AskingOfEveryPath("IS_AUTHENTICATED_2FA_IN_PROGRESS", "ROLE_ADMIN"))

    assert not await decider.is_accessible(a_request("/2fa"))


async def test_the_logout_path_is_open_whatever_the_rules_ask() -> None:
    assert await _decider().is_accessible(a_request("/logout"))


async def test_without_a_logout_its_path_is_no_different() -> None:
    decider = _decider(logout_path=None)

    assert not await decider.is_accessible(a_request("/logout"))
