"""The step's enrolment routes, described as inert data."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

__all__ = ["EnrollmentConfig"]


@dataclass(frozen=True, slots=True)
class EnrollmentConfig:
    """Whether users manage their second factors through the step's own routes, and how.

    Off unless switched on: an application that writes its own pages over the
    public services — ``TotpEnrollment``, ``BackupCodeManagerInterface``,
    ``EmailEnrollment`` — leaves it off, and the routes answer ``404``.
    Switched on, every action — beginning, confirming, sending a code again,
    removing a factor, issuing backup codes — asks for a recent sign-in, and a
    second factor recently proven where the user holds one: the bundle refuses
    to build unless ``recency_requires_second_factor`` is on, so a password
    alone, or a browser trusted to skip the step, never changes what protects
    an account.

    A form posted to a route is answered with a ``303`` back to ``page``,
    the outcome kept for the page to show once. The page is the application's
    own, by default at ``/account/two-factor``: the routes sit under it — the
    status at ``/account/two-factor/status`` — and none at it, so the page
    and the routes are served side by side behind one access rule.

    Attributes:
        enabled: Whether the routes serve.
        page: Where a form posted to a route is sent back to.
        csrf_token_id: The id a form's forgery token is minted under.
        csrf_parameter: The form field the forgery token is posted under.
        csrf_header: The header a script sends the forgery token in — to the
            enrolment routes and, whether they serve or not, to the code
            form's route sending an emailed code again: one header for every
            route of the step. The resend's token is the code form's own, its
            id and field the firewall's step's.
        result_lifetime: How many seconds an outcome carrying a secret —
            fresh backup codes — waits in the session for the page to show it.
        secret_display_lifetime: How many seconds after an authenticator app's
            enrolment began its secret is still shown, to a recent sign-in.

    Raises:
        InvalidConfigurationError: When ``page`` is not a path of this host —
            not starting with a slash, or starting with two slashes or a slash
            and a backslash, which a browser follows to another host — or a
            lifetime is not positive.
    """

    enabled: bool = False
    page: str = "/account/two-factor"
    csrf_token_id: str = "two_factor_enrollment"  # noqa: S105 -- the id a token is minted under, not a secret
    csrf_parameter: str = "_csrf_token"
    csrf_header: str = "X-CSRF-Token"
    result_lifetime: int = 60
    secret_display_lifetime: int = 600

    def __post_init__(self) -> None:
        """Refuse a page no browser can be sent to, and a lifetime that ends before it starts."""
        if not self.page.startswith("/") or self.page.startswith(("//", "/\\")):
            raise InvalidConfigurationError(
                f'The setting "enrollment.page" is {self.page!r}; name the path of the page a '
                "form posted to an enrolment route is sent back to, starting with one slash: a "
                'browser follows "//" or "/\\" to another host.',
            )
        for setting, value in (
            ("result_lifetime", self.result_lifetime),
            ("secret_display_lifetime", self.secret_display_lifetime),
        ):
            if value < 1:
                raise InvalidConfigurationError(
                    f'The setting "enrollment.{setting}" is {value}; it must be at least 1.',
                )
