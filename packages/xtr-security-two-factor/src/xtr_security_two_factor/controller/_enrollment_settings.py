"""What the deployment configured the enrolment routes with, as the guard reads it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["EnrollmentSettings"]


@final
@dataclass(frozen=True, slots=True)
class EnrollmentSettings:
    """What the deployment configured the enrolment routes with.

    Attributes:
        page: Where a form posted to a route is sent back to.
        csrf_token_id: The id a form's forgery token is minted under.
        csrf_parameter: The form field the forgery token is posted under.
        csrf_header: The header a script sends the forgery token in.
        second_factor_methods: The methods a proof of the second factor is
            recorded under.
        result_lifetime: How many seconds an outcome carrying backup codes
            waits in the session.
        secret_display_lifetime: How many seconds after an authenticator
            app's enrolment began its secret is still shown.
    """

    page: str
    csrf_token_id: str
    csrf_parameter: str
    csrf_header: str
    second_factor_methods: frozenset[str]
    result_lifetime: int
    secret_display_lifetime: int
