"""The authentication error raised when a token payload lacks the id claim."""

from __future__ import annotations

from typing import ClassVar

from xtr_security_core.exception import AuthenticationError
from xtr_translation_contracts import replace_parameters

__all__ = ["InvalidPayloadError"]


class InvalidPayloadError(AuthenticationError):
    """A verified token carried no claim naming the user it stands for.

    The signature checked, but the claim the manager reads the user's
    identifier from — the configured user-id claim — was absent, so the token
    proves nobody. Drawn from
    :class:`~xtr_security_core.exception.AuthenticationError`.

    The public key is one text for every claim, the claim written in through
    ``%key%``, so a translation catalogue holds it once.

    Attributes:
        invalid_key: The claim the payload was expected to carry.
    """

    MESSAGE_KEY: ClassVar[str] = 'Unable to find key "%key%" in the token payload.'

    def __init__(self, invalid_key: str, message: str | None = None) -> None:
        """Record the ``invalid_key`` the payload did not carry."""
        self.invalid_key: str = invalid_key
        data = {"%key%": invalid_key}
        super().__init__(
            message if message is not None else replace_parameters(self.MESSAGE_KEY, data),
            message_data=data,
        )
