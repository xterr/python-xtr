"""The stored authenticator-app enrolment a deployment gets when it asks for nothing more."""

from __future__ import annotations

from .abstract_totp_credential import AbstractTotpCredential

__all__ = ["TotpCredential"]


class TotpCredential(AbstractTotpCredential):
    """An authenticator-app enrolment, with exactly what the second step needs.

    The default behind the ``totp_credential.classname`` setting, and the
    class the shipped table is mapped to. It adds nothing: a deployment that
    needs more — a name for the device, who enrolled it on whose behalf —
    extends
    :class:`~xtr_security_two_factor.model.abstract_totp_credential.AbstractTotpCredential`
    or this class and names the result in that setting.
    """
