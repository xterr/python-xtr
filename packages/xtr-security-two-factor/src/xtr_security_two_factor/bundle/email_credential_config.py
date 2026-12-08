"""Which class a deployment's email addresses are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
from xtr_security_two_factor.model.email_credential import EmailCredential

__all__ = ["EmailCredentialConfig"]


@dataclass(frozen=True, slots=True)
class EmailCredentialConfig:
    """The class this deployment keeps the email addresses codes are sent to as.

    The shipped :class:`~xtr_security_two_factor.model.EmailCredential` is
    enough for a deployment that needs nothing of its own. One that needs
    columns beside the address names its own class here, and every address the
    second step stores is one of it. Kept in a database, the class is the
    application's to map, with
    :class:`~xtr_security_two_factor.persistence.mapping.EmailCredentialMappingMixin`
    for the address's columns; the stored repository reads and writes it, and
    the shipped table is left out.

    Attributes:
        classname: The class addresses are, which must carry
            :class:`~xtr_security_two_factor.model.AbstractEmailCredential`'s
            behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractEmailCredential``.
    """

    classname: type[AbstractEmailCredential] = field(default=EmailCredential)

    def __post_init__(self) -> None:
        """Refuse a class that is not an address."""
        _refuse_unless_an_address(self.classname)


def _refuse_unless_an_address(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying an address's behaviour.

    Takes a plain object on purpose: the field's annotation says what an
    address class is, but a configuration is written in an application that
    may never be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractEmailCredential``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractEmailCredential):
        raise InvalidConfigurationError(
            f'The setting "email_credential.classname" is {configured!r}, which is not a '
            f"subclass of {AbstractEmailCredential.__module__}."
            f"{AbstractEmailCredential.__qualname__}; an address class carries that base's "
            "behaviour.",
        )
