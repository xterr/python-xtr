"""Which class a deployment's credential records are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError
from xtr_security_webauthn.model.abstract_credential_record import AbstractCredentialRecord
from xtr_security_webauthn.model.credential_record import CredentialRecord

__all__ = ["CredentialRecordConfig"]


@dataclass(frozen=True, slots=True)
class CredentialRecordConfig:
    """The class this deployment keeps its passkeys' records as.

    The shipped :class:`~xtr_security_webauthn.model.CredentialRecord` is enough
    for a deployment that needs nothing of its own. One that needs columns
    beside the record names its own class here, and every registration makes
    its record as one. Kept in a database, the class is the application's to
    map, with
    :class:`~xtr_security_webauthn.persistence.mapping.CredentialRecordMappingMixin`
    for the record's columns; the stored repository reads and writes it, and
    the shipped table is left out.

    Attributes:
        classname: The class records are, which must carry
            :class:`~xtr_security_webauthn.model.AbstractCredentialRecord`'s
            behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractCredentialRecord``.
    """

    classname: type[AbstractCredentialRecord] = field(default=CredentialRecord)

    def __post_init__(self) -> None:
        """Refuse a class that is not a record."""
        _refuse_unless_a_record(self.classname)


def _refuse_unless_a_record(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying a record's behaviour.

    Takes a plain object on purpose: the field's annotation says what a record
    class is, but a configuration is written in an application that may never
    be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractCredentialRecord``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractCredentialRecord):
        raise InvalidConfigurationError(
            f'The setting "credential_record.classname" is {configured!r}, which is not a '
            f"subclass of {AbstractCredentialRecord.__module__}."
            f"{AbstractCredentialRecord.__qualname__}; a record class carries that base's "
            "behaviour.",
        )
