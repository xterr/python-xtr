"""What every passkey route asks of a request before it reads or changes the user's passkeys."""

from __future__ import annotations

import pytest
from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.passkey_routes import PasskeyRoutes, answered
from xtr_security_webauthn.controller._admitted import Admitted
from xtr_security_webauthn.controller._passkey_guard import current_credential_of

pytestmark = pytest.mark.anyio


async def test_a_firewall_running_no_passkeys_answers_404_before_anything_else() -> None:
    routes = PasskeyRoutes(firewall=None)

    answer = await routes.guard().admit(routes.request(media_type="text/plain"), routes.response())

    assert not isinstance(answer, Admitted)
    assert answer.get_status_code() == 404
    assert await routes.guard().signed_in(routes.request()) is None


@pytest.mark.parametrize("remembered", [None, True])
async def test_a_sign_in_not_finished_is_denied_before_the_forgery_check(
    remembered: bool | None,
) -> None:
    routes = PasskeyRoutes()
    if remembered:
        _ = routes.sign_in(remembered=True)

    with pytest.raises(AccessDeniedError):
        _ = await routes.guard().admit(routes.request(media_type="text/plain"), routes.response())


@pytest.mark.parametrize("media_type", ["text/plain", "application/x-www-form-urlencoded"])
async def test_a_request_no_script_sent_is_refused_before_the_standing_is_asked(
    media_type: str,
) -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    routes.change_guard.answer = FactorChangeStanding.SECOND_FACTOR_REQUIRED

    answer = await routes.guard().admit(routes.request(media_type=media_type), routes.response())

    assert not isinstance(answer, Admitted)
    status, document = await answered(answer)
    assert (status, document["error"]) == (403, "invalid_csrf_token")
    assert routes.change_guard.asked == []


async def test_a_sign_in_that_proved_no_second_factor_is_refused() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    routes.change_guard.answer = FactorChangeStanding.SECOND_FACTOR_REQUIRED

    answer = await routes.guard().admit(routes.request(), routes.response())

    assert not isinstance(answer, Admitted)
    status, document = await answered(answer)
    assert (status, document["error"]) == (403, "second_factor_required")
    assert "no-store" in answer.get_header_line("cache-control")


async def test_a_sign_in_no_longer_recent_signs_in_again_the_session_marked() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    routes.change_guard.answer = FactorChangeStanding.REAUTHENTICATION_REQUIRED

    answer = await routes.guard().admit(routes.request(), routes.response())

    assert not isinstance(answer, Admitted)
    status, document = await answered(answer)
    assert (status, document["error"]) == (403, "reauthentication_required")
    assert (
        await routes.session.get(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)
        == AuthenticatedVoter.IS_AUTHENTICATED_RECENTLY
    )


async def test_a_recent_sign_in_is_admitted_weighed_in_the_firewall_s_realm() -> None:
    routes = PasskeyRoutes()
    token = routes.sign_in()

    admitted = await routes.guard().admit(routes.request(), routes.response())

    assert isinstance(admitted, Admitted)
    assert (admitted.user, admitted.token, admitted.session) == (routes.user, token, routes.session)
    assert admitted.firewall.realm == "default"
    assert routes.change_guard.asked == [("ada", "main", "default")]


def test_the_passkey_a_sign_in_used_is_read_off_its_token() -> None:
    routes = PasskeyRoutes()

    assert current_credential_of(routes.sign_in()) is None
    assert current_credential_of(routes.sign_in(credential_id=b"\x01" * 16)) == (
        "AQEBAQEBAQEBAQEBAQEBAQ"
    )
