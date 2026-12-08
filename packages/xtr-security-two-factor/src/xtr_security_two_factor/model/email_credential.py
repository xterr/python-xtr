"""The stored email address a deployment gets when it asks for nothing more."""

from __future__ import annotations

from .abstract_email_credential import AbstractEmailCredential

__all__ = ["EmailCredential"]


class EmailCredential(AbstractEmailCredential):
    """An email address a second factor is sent to, with exactly what the step needs.

    The default behind the ``email_credential.classname`` setting, and the
    class the shipped table is mapped to. It adds nothing: a deployment that
    needs more extends
    :class:`~xtr_security_two_factor.model.abstract_email_credential.AbstractEmailCredential`
    or this class and names the result in that setting.
    """
