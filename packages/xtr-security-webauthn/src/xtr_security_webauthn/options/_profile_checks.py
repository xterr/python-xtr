"""The settings every profile shares, refused the same way."""

from __future__ import annotations

from xtr_security_webauthn._challenge import MIN_CHALLENGE_LENGTH
from xtr_security_webauthn._timeouts import MAX_TIMEOUT, MIN_TIMEOUT, is_allowed_timeout
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

__all__ = ["refuse_an_unusable_profile"]


def refuse_an_unusable_profile(ceremony: str, challenge_length: int, timeout: int) -> None:
    """Refuse a profile of ``ceremony`` whose challenge or timeout no ceremony should run with.

    Raises:
        InvalidConfigurationError: When the challenge is under 16 bytes, which
            a guess could reach, or the timeout lies outside half a minute to
            ten minutes — how long the browser gives the user, and how long
            the options wait for the response.
    """
    if challenge_length < MIN_CHALLENGE_LENGTH:
        raise InvalidConfigurationError(
            f'The setting "challenge_length" of a {ceremony} profile is {challenge_length}; '
            f"a challenge has {MIN_CHALLENGE_LENGTH} bytes at least."
        )
    if not is_allowed_timeout(timeout):
        raise InvalidConfigurationError(
            f'The setting "timeout" of a {ceremony} profile is {timeout}; it is {MIN_TIMEOUT} '
            f"to {MAX_TIMEOUT} milliseconds."
        )
