"""The voters granting what a passkey sign-in proved about its user.

:class:`IsUserPresentVoter` grants ``IS_USER_PRESENT`` and :class:`IsUserVerifiedVoter`
``IS_USER_VERIFIED``, each from the marks the sign-in left on its token.
"""

from __future__ import annotations

from .is_user_present_voter import IsUserPresentVoter
from .is_user_verified_voter import IsUserVerifiedVoter

__all__ = ["IsUserPresentVoter", "IsUserVerifiedVoter"]
