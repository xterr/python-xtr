"""The stored emailed code a deployment gets when it asks for no columns of its own."""

from __future__ import annotations

from .abstract_email_auth_code import AbstractEmailAuthCode

__all__ = ["EmailAuthCode"]


class EmailAuthCode(AbstractEmailAuthCode):
    """A code sent by email, with exactly what the second step needs.

    The default behind the ``email_auth_code.classname`` setting, and the
    class the shipped table is mapped to. It adds nothing: a deployment that
    needs more extends
    :class:`~xtr_security_two_factor.model.abstract_email_auth_code.AbstractEmailAuthCode`
    or this class and names the result in that setting.
    """
