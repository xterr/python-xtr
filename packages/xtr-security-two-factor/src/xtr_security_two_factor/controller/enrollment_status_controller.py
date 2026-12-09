"""The endpoint a signed-in user reads which second factors they hold at."""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING, final, override

from xtr_security_http.util import json_answer

from ._answers import not_found

if TYPE_CHECKING:
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

    from ._enrollment_guard import EnrollmentGuard

__all__ = ["EnrollmentStatusController"]


@final
class EnrollmentStatusController:
    """Answers which second factors the signed-in user holds and began, in JSON.

    The same status the enrolment page's
    :class:`~xtr_security_two_factor.decorator.TwoFactorEnrollmentContext`
    carries, for a client speaking JSON: for each factor the deployment
    offers, whether it is confirmed or begun, how many backup codes are left,
    and the addresses masked. Reading changes nothing, so it asks a finished
    sign-in and nothing more: no forgery token, no recent sign-in.

    It answers ``404`` when the enrolment routes are off, and on a firewall
    running no second step. An application rendering its own enrolment page
    at this route's path leaves this route out of its routes file.
    """

    __slots__ = ("_enabled", "_guard")

    def __init__(self, guard: EnrollmentGuard, *, enabled: bool) -> None:
        """Answer through ``guard``, or ``404`` unless ``enabled``."""
        self._guard = guard
        self._enabled = enabled

    @override
    def __repr__(self) -> str:
        """Name the type and whether the routes serve, which is configuration."""
        return f"{type(self).__name__}(enabled={self._enabled!r})"

    async def index_action(
        self,
        request: ServerRequestInterface,
        response: Response,
    ) -> Response:
        """Answer with the factors the signed-in user holds and began.

        Raises:
            AccessDeniedError: When the sign-in is not finished.
        """
        if not self._enabled:
            return not_found(response)
        signed_in = await self._guard.signed_in(request)
        if signed_in is None:
            return not_found(response)
        user, _, firewall = signed_in
        factors = await self._guard.enrolled_factors()
        status = await factors.status(firewall.realm, user.get_user_identifier())
        return await json_answer(response, HTTPStatus.OK, status.to_document())
