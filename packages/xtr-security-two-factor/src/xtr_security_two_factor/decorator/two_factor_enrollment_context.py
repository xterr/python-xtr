"""What an enrolment page is rendered from."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, final

from xtr_security_two_factor.enrollment.two_factor_enrollment_status import (
    TwoFactorEnrollmentStatus,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["TwoFactorEnrollmentContext"]


@final
@dataclass(frozen=True, slots=True)
class TwoFactorEnrollmentContext:
    """Everything a page needs to let a signed-in user manage their second factors.

    The markup is the application's own: this says which factors the user
    holds and began, where each action posts — every route found by the
    endpoint it calls, wherever the routes file put it — the forgery token to
    post with, and what came of the last action a form posted, told once. The
    route rendering the page receives it through
    :class:`~xtr_security_two_factor.decorator.two_factor_enrollment_form.TwoFactorEnrollmentForm`.

    An authenticator app's secret is shown only while the sign-in may change
    the factors and the enrolment began less than
    ``enrollment.secret_display_lifetime`` seconds ago; it is read back from
    the enrolment begun, never from the session. Backup codes just issued are
    shown once, and only for ``enrollment.result_lifetime`` seconds after.

    Attributes:
        status: Which factors the user holds and began.
        paths: Where each route is mounted, by its name — ``None`` for one no
            routes file includes.
        csrf_token_id: The id the forgery token of every form is minted under.
        csrf_parameter_name: The field the forgery token is posted under.
        csrf_header_name: The header a script sends the forgery token in.
        recent: Whether the sign-in may change the factors now: an action
            posted otherwise asks for a fresh sign-in first.
        second_factor_required: Whether the sign-in proved no second factor
            while the user holds one — the step skipped for its address or by
            a condition: such a sign-in cannot change the factors, and signing
            in again from where it is skipped would not help.
        action: The route the last form posted to, told once, or ``None``.
        outcome: What it did — ``begun``, ``sent``, ``confirmed``,
            ``removed``, ``generated`` — or ``None``.
        error: Why it refused — ``invalid_code``, ``too_many_attempts``,
            ``too_soon``, ``send_failed``, ``invalid_address``,
            ``nothing_begun``, ``not_enrolled``,
            ``second_factor_required`` — or ``None``.
        retry_after: How many seconds to wait before asking again, when that
            is why it refused.
        backup_codes: The backup codes just issued, shown this once.
        totp_provisioning_uri: The ``otpauth://`` URI of the authenticator
            app begun, while it may be shown, or ``None``.
        totp_secret: Its secret in base32, as an app asks for it typed, while
            it may be shown, or ``None``.
    """

    status: TwoFactorEnrollmentStatus = field(default_factory=TwoFactorEnrollmentStatus)
    paths: Mapping[str, str | None] = field(default_factory=dict[str, str | None])
    csrf_token_id: str = "two_factor_enrollment"  # noqa: S105 -- the id a token is minted under, not a secret
    csrf_parameter_name: str = "_csrf_token"
    csrf_header_name: str = "X-CSRF-Token"
    recent: bool = False
    second_factor_required: bool = False
    action: str | None = None
    outcome: str | None = None
    error: str | None = None
    retry_after: int = 0
    backup_codes: tuple[str, ...] = field(default=(), repr=False)
    totp_provisioning_uri: str | None = field(default=None, repr=False)
    totp_secret: str | None = field(default=None, repr=False)
