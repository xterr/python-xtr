"""What a pending sign-in is allowed before its second step is done.

- :class:`TwoFactorAccessDecider` — whether the firewall's own rules already open
  a request to a pending sign-in.
- :class:`TwoFactorInProgressVoter` — grants ``IS_AUTHENTICATED_2FA_IN_PROGRESS``,
  the attribute of the second step's own paths, to a pending sign-in.
"""

from __future__ import annotations

from .two_factor_access_decider import TwoFactorAccessDecider
from .voter import TwoFactorInProgressVoter

__all__ = ["TwoFactorAccessDecider", "TwoFactorInProgressVoter"]
