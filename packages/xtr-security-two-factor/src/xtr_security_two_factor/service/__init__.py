"""Services around the second step rather than inside it.

What a deployment needs that no sign-in ever asks for. One contract so far:
forgetting every second factor a user holds at once — what an account
recovery, a lost phone or an administrator's reset has to do —
:class:`CredentialsRevokerInterface`, and :class:`CredentialsRevoker`, which
does it through the repositories.
"""

from __future__ import annotations

from .credentials_revoker import CredentialsRevoker
from .credentials_revoker_interface import CredentialsRevokerInterface

__all__ = ["CredentialsRevoker", "CredentialsRevokerInterface"]
