"""What an enrolment page shows, once, of the last action a form posted.

A form posted to an enrolment route is answered with a redirect, and the page
it lands on is rendered on the next request. What came of the action is kept in
the session in between and read by the page once. Backup codes are the one
secret kept so — they are never shown again — and only for a little while: an
outcome carrying them is kept with the instant it ends, and dropped unread
past it. An authenticator app's secret is never kept here: the page reads it
back from the enrolment begun.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

if TYPE_CHECKING:
    from xtr_http_foundation.session import SessionInterface

__all__ = [
    "EnrollmentResult",
    "drop_expired_result",
    "forget_send_failure",
    "keep_result",
    "take_result",
]

_KEY: Final = "_two_factor.enrollment_result"
"""The session key the outcome is kept under."""

_SEND_FAILED: Final = "send_failed"
"""The refusal of a code the mailer could not send."""


@final
@dataclass(frozen=True, slots=True)
class EnrollmentResult:
    """What came of the last action a form posted to an enrolment route.

    Attributes:
        action: The route's name.
        outcome: What it did — ``begun``, ``sent``, ``confirmed``,
            ``removed``, ``generated`` — or ``None`` when it refused.
        error: Why it refused, or ``None`` when it did not.
        retry_after: How many seconds to wait before asking again, when that
            is why it refused; ``0`` otherwise.
        backup_codes: The backup codes just issued, shown this once.
    """

    action: str
    outcome: str | None = None
    error: str | None = None
    retry_after: int = 0
    backup_codes: tuple[str, ...] = ()


async def keep_result(
    session: SessionInterface,
    result: EnrollmentResult,
    *,
    expires_at: int | None = None,
) -> None:
    """Keep ``result`` for the page to show once, until the Unix time ``expires_at`` if given."""
    await session.set(
        _KEY,
        {
            "action": result.action,
            "outcome": result.outcome,
            "error": result.error,
            "retry_after": result.retry_after,
            "backup_codes": list(result.backup_codes),
            "expires_at": expires_at,
        },
    )


async def take_result(session: SessionInterface, now: int) -> EnrollmentResult | None:
    """Return the outcome the session keeps, forgetting it; ``None`` when none is, or it ended.

    Args:
        session: The session the outcome was kept in.
        now: The current Unix time, an ended outcome is dropped at.
    """
    kept = await session.remove(_KEY)
    if not isinstance(kept, Mapping):
        return None
    result = cast("Mapping[str, object]", kept)
    if _has_ended(result, now):
        return None
    action, outcome, error = result.get("action"), result.get("outcome"), result.get("error")
    retry_after, codes = result.get("retry_after"), result.get("backup_codes")
    if not isinstance(action, str):
        return None
    return EnrollmentResult(
        action=action,
        outcome=outcome if isinstance(outcome, str) else None,
        error=error if isinstance(error, str) else None,
        retry_after=retry_after if isinstance(retry_after, int) else 0,
        backup_codes=tuple(code for code in codes if isinstance(code, str))
        if isinstance(codes, Sequence) and not isinstance(codes, str)
        else (),
    )


async def drop_expired_result(session: SessionInterface, now: int) -> None:
    """Forget the outcome the session keeps once it ended, read or not.

    Asked at the start of every enrolment action and every read of the
    status or the page: backup codes nobody came back for leave the session
    as soon as they end, not whenever the page is next shown.

    Args:
        session: The session the outcome was kept in.
        now: The current Unix time, an ended outcome is dropped at.
    """
    kept = await session.get(_KEY)
    if isinstance(kept, Mapping) and _has_ended(cast("Mapping[str, object]", kept), now):
        _ = await session.remove(_KEY)


async def forget_send_failure(session: SessionInterface) -> None:
    """Forget a kept refusal of a code the mailer could not send: a code went out since.

    A client speaking JSON is told in the answer and keeps nothing for the
    page, so a failure a form was told before would otherwise still be shown
    after a code reached the address. Any other outcome kept is left alone.
    """
    kept = await session.get(_KEY)
    if (
        isinstance(kept, Mapping)
        and cast("Mapping[str, object]", kept).get("error") == _SEND_FAILED
    ):
        _ = await session.remove(_KEY)


def _has_ended(result: Mapping[str, object], now: int) -> bool:
    """Tell whether ``result`` was kept with an end that ``now`` reached."""
    expires_at = result.get("expires_at")
    return isinstance(expires_at, int) and expires_at <= now
