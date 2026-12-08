"""What the step's enrolment routes read of a user's factors.

:class:`TwoFactorEnrollmentStatus` is which factors a user holds and began —
what the status route answers with, and what the enrolment page's
:class:`~xtr_security_two_factor.decorator.TwoFactorEnrollmentContext` carries.
The services enrolling each factor live with it:
:class:`~xtr_security_two_factor.totp.TotpEnrollment`,
:class:`~xtr_security_two_factor.email.EmailEnrollment` and
:class:`~xtr_security_two_factor.backup_code.BackupCodeManagerInterface`.
"""

from __future__ import annotations

from .two_factor_enrollment_status import TwoFactorEnrollmentStatus

__all__ = ["TwoFactorEnrollmentStatus"]
