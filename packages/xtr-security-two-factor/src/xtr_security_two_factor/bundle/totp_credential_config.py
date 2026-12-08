"""Which class a deployment's authenticator-app enrolments are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential

__all__ = ["TotpCredentialConfig"]


@dataclass(frozen=True, slots=True)
class TotpCredentialConfig:
    """The class this deployment keeps its authenticator-app enrolments as.

    The shipped :class:`~xtr_security_two_factor.model.TotpCredential` is
    enough for a deployment that needs nothing of its own. One that needs
    columns beside the enrolment names its own class here, and every
    enrolment the second step stores is one of it. Kept in a database, the
    class is the application's to map, with
    :class:`~xtr_security_two_factor.persistence.mapping.TotpCredentialMappingMixin`
    for the enrolment's columns; the stored repository reads and writes it,
    and the shipped table is left out.

    Attributes:
        classname: The class enrolments are, which must carry
            :class:`~xtr_security_two_factor.model.AbstractTotpCredential`'s
            behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractTotpCredential``.
    """

    classname: type[AbstractTotpCredential] = field(default=TotpCredential)

    def __post_init__(self) -> None:
        """Refuse a class that is not an enrolment."""
        _refuse_unless_an_enrolment(self.classname)


def _refuse_unless_an_enrolment(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying an enrolment's behaviour.

    Takes a plain object on purpose: the field's annotation says what an
    enrolment class is, but a configuration is written in an application that
    may never be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractTotpCredential``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractTotpCredential):
        raise InvalidConfigurationError(
            f'The setting "totp_credential.classname" is {configured!r}, which is not a subclass '
            f"of {AbstractTotpCredential.__module__}.{AbstractTotpCredential.__qualname__}; an "
            "enrolment class carries that base's behaviour.",
        )
