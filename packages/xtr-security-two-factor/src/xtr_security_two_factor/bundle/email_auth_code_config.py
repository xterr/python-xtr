"""Which class a deployment's emailed codes are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode

__all__ = ["EmailAuthCodeConfig"]


@dataclass(frozen=True, slots=True)
class EmailAuthCodeConfig:
    """The class this deployment keeps the codes it sends by email as.

    The shipped :class:`~xtr_security_two_factor.model.EmailAuthCode` is
    enough for a deployment that needs nothing of its own. One that needs
    columns beside the code names its own class here, and every code the
    second step stores is one of it. Kept in a database, the class is the
    application's to map, with
    :class:`~xtr_security_two_factor.persistence.mapping.EmailAuthCodeMappingMixin`
    for the code's columns; the stored repository reads and writes it, and the
    shipped table is left out.

    Attributes:
        classname: The class emailed codes are, which must carry
            :class:`~xtr_security_two_factor.model.AbstractEmailAuthCode`'s
            behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractEmailAuthCode``.
    """

    classname: type[AbstractEmailAuthCode] = field(default=EmailAuthCode)

    def __post_init__(self) -> None:
        """Refuse a class that is not an emailed code."""
        _refuse_unless_an_emailed_code(self.classname)


def _refuse_unless_an_emailed_code(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying an emailed code's behaviour.

    Takes a plain object on purpose: the field's annotation says what a code
    class is, but a configuration is written in an application that may never
    be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractEmailAuthCode``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractEmailAuthCode):
        raise InvalidConfigurationError(
            f'The setting "email_auth_code.classname" is {configured!r}, which is not a subclass '
            f"of {AbstractEmailAuthCode.__module__}.{AbstractEmailAuthCode.__qualname__}; an "
            "emailed code class carries that base's behaviour.",
        )
