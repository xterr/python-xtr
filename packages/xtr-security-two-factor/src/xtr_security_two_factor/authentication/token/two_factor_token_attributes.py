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

    TRUSTED_DEVICE: Final[str] = "two_factor_trusted_device"
    """Set on a first factor's token whose second step a trusted browser skipped.

    The sign-in proved no second factor — it records none — and a reader that
    needs one asks again: the trust resolver, when a recent second factor is
    required, counts such a sign-in recent only once a second factor is.
    """

    RE_AUTHENTICATION: Final[str] = "two_factor_re_authentication"
    """Set on a pending token whose first factor answered a re-authentication.

    Holds what the re-authentication asked for — an authorization server's
    ``prompt=login``, a recent sign-in demanded. The login form ends a
    re-authentication as its password is proven; the pending step puts the
    request back in the session until the second factor is proven too, so a
    password typed again over an abandoned step is still a re-authentication.
    """
