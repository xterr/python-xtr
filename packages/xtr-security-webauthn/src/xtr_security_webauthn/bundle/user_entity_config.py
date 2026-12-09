"""Which class a deployment's user entities are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.model.abstract_user_entity import AbstractUserEntity
from xtr_security_webauthn.model.user_entity import UserEntity

__all__ = ["UserEntityConfig"]


@dataclass(frozen=True, slots=True)
class UserEntityConfig:
    """The class this deployment keeps the users its passkeys sign in as.

    The shipped :class:`~xtr_security_webauthn.model.UserEntity` is enough for
    a deployment that needs nothing of its own. One that needs columns beside
    the entity names its own class here, and every first registration makes
    its user's entity as one. Kept in a database, the class is the
    application's to map, with
    :class:`~xtr_security_webauthn.persistence.mapping.UserEntityMappingMixin`
    for the entity's columns.

    Attributes:
        classname: The class entities are, which must carry
            :class:`~xtr_security_webauthn.model.AbstractUserEntity`'s behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractUserEntity``.
    """

    classname: type[AbstractUserEntity] = field(default=UserEntity)

    def __post_init__(self) -> None:
        """Refuse a class that is not a user entity."""
        _refuse_unless_an_entity(self.classname)


def _refuse_unless_an_entity(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying a user entity's behaviour.

    Takes a plain object on purpose: the field's annotation says what an entity
    class is, but a configuration is written in an application that may never
    be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractUserEntity``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractUserEntity):
        raise InvalidConfigurationError(
            f'The setting "user_entity.classname" is {configured!r}, which is not a '
            f"subclass of {AbstractUserEntity.__module__}.{AbstractUserEntity.__qualname__}; "
            "an entity class carries that base's behaviour.",
        )
