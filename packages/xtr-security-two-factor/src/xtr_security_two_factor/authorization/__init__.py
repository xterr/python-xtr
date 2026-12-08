"""What a pending sign-in is allowed before its second step is done.

- :class:`TwoFactorAccessDecider` — whether a pending sign-in may reach a request:
  a path its firewall's rules open to anyone or to the step itself, or the
  firewall's logout path.
- :class:`TwoFactorInProgressVoter` — grants ``IS_AUTHENTICATED_2FA_IN_PROGRESS``,
  the attribute of the second step's own paths, to a pending sign-in.
"""

from __future__ import annotations

from .two_factor_access_decider import TwoFactorAccessDecider
from .voter import TwoFactorInProgressVoter

__all__ = ["TwoFactorAccessDecider", "TwoFactorInProgressVoter"]
