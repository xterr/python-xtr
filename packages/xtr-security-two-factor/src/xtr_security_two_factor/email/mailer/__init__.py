"""The codes emailed through xtr-mailer: the one sender of the codes the package ships.

Importing this package imports xtr-mailer and xtr-mime, which the ``mailer``
extra installs; the rest of the email factor never does, so an application
sending its codes its own way needs neither.
"""

from __future__ import annotations

from .mailer_auth_code_mailer import MailerAuthCodeMailer

__all__ = ["MailerAuthCodeMailer"]
