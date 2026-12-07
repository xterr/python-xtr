"""The names of the marks the second step leaves on a token."""

from __future__ import annotations

from typing import Final, final

__all__ = ["TwoFactorTokenAttributes"]


@final
class TwoFactorTokenAttributes:
    """One name per attribute the second step sets on a token.

    A token's attributes travel with it into the session, so every mark set
    under these names is a flag JSON keeps as it is — never an object. The
    names are what sessions already written carry, so they stay as they are.
    """

    COMPLETE: Final[str] = "2fa_complete"
    """Set on the first factor's token when the second step hands it back, finished.

    Completing the step creates that token again, and the step deciding
    whether a created token owes a second factor leaves one carrying this
    mark alone: asking for the second factor again would never end.
    """

    USE_REMEMBER_ME: Final[str] = "use_remember_me"
    """Set on a pending token whose first factor asked to be remembered.

    The remember-me cookie is held back until the second step is done: issued
    after the first factor alone, it would sign the browser in again past the
    second step. The step asks for the cookie again when it completes, as the
    first factor asked.
    """
