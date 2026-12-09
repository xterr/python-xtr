"""Asking a sign-in too old to change the factors to sign in again.

A sign-in no longer recent — past its window, or let past the second step by a
trusted browser — signs in again before it changes what protects an account.
A client speaking JSON is told so; a form is denied the way an
``IS_AUTHENTICATED_RECENTLY`` rule denies it, so the firewall's entry point asks
for the password and the second factor again and comes back to the enrolment
page. Either way the session is marked as asked to re-authenticate, as the
firewall's entry point marks it for a form: the next login of the session
proves its second factor even on a browser trusted to skip it.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

from xtr_security_core.authorization.access_decision import AccessDecision
from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.authorization.voter.authenticated_voter import AuthenticatedVoter
from xtr_security_core.authorization.voter.vote import Vote
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util.target_path import save_target_path

from ._answers import error_answer
from ._messages import SIGN_IN_AGAIN

if TYPE_CHECKING:
    from xtr_http_kernel.bridge import Response
    from xtr_translation_contracts import TranslatorInterface

    from ._admitted import Admitted

__all__ = ["sign_in_again"]


async def sign_in_again(
    admitted: Admitted,
    response: Response,
    *,
    page: str,
    translator: TranslatorInterface | None,
) -> Response:
    """Ask the admitted sign-in to be made again: told in JSON, the firewall's denial for a form.

    Args:
        admitted: The sign-in too old to change the factors.
        response: The response a client speaking JSON is answered with.
        page: The enrolment page a form comes back to once signed in again.
        translator: Translates the message told in JSON, or ``None``.

    Raises:
        AccessDeniedError: For a form: the denial an
            ``IS_AUTHENTICATED_RECENTLY`` rule makes, the enrolment page kept
            as the path to come back to.
    """
    recency = AuthenticatedVoter.IS_AUTHENTICATED_RECENTLY
    if admitted.session is not None:
        await admitted.session.set(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE, recency)
    if admitted.as_json:
        return await error_answer(
            response,
            HTTPStatus.FORBIDDEN,
            FactorChangeStanding.REAUTHENTICATION_REQUIRED.value,
            SIGN_IN_AGAIN,
            translator,
        )
    if admitted.session is not None:
        # The firewall keeps the path it was heading for only for a GET: a
        # form's POST has no page to come back to, so the page is kept.
        await save_target_path(admitted.session, admitted.firewall.name, page)
    vote = Vote(result=Access.DENIED)
    vote.request_re_authentication(recency)
    raise AccessDeniedError(
        "Managing second factors needs a recent sign-in.",
        attributes=(recency,),
        access_decision=AccessDecision(is_granted=False, votes=[vote]),
    )
