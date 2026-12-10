"""What the step's enrolment routes read of a user's factors, and who may change them.

:class:`TwoFactorEnrollmentStatus` is which factors a user holds and began —
what the status route answers with, and what the enrolment page's
:class:`~xtr_security_two_factor.decorator.TwoFactorEnrollmentContext` carries.
:class:`TwoFactorChangeGuard` weighs whether a finished sign-in may change
them, for the step's routes and every other package asking the family's guard.
The services enrolling each factor live with it:
:class:`~xtr_security_two_factor.totp.TotpEnrollment`,
:class:`~xtr_security_two_factor.email.EmailEnrollment` and
:class:`~xtr_security_two_factor.backup_code.BackupCodeManagerInterface`.
"""

from __future__ import annotations

from .two_factor_change_guard import TwoFactorChangeGuard
from .two_factor_enrollment_status import TwoFactorEnrollmentStatus

__all__ = ["TwoFactorChangeGuard", "TwoFactorEnrollmentStatus"]
