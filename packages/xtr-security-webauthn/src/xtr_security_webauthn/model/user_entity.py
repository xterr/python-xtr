"""The stored user entity a deployment gets when it asks for nothing more."""

from __future__ import annotations

from .abstract_user_entity import AbstractUserEntity

__all__ = ["UserEntity"]


class UserEntity(AbstractUserEntity):
    """A user a passkey signs in, with exactly what the package needs.

    The default class a first registration makes its user's entity as. It adds
    nothing: a deployment that needs more — a column of its own — extends
    :class:`~xtr_security_webauthn.model.abstract_user_entity.AbstractUserEntity`
    or this class.
    """
