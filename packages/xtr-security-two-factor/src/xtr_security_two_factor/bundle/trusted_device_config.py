"""Which class a deployment's trusted browsers are."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# model's base cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field

from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.model.trusted_device import TrustedDevice

__all__ = ["TrustedDeviceConfig"]


@dataclass(frozen=True, slots=True)
class TrustedDeviceConfig:
    """The class this deployment keeps its trusted browsers as.

    The shipped :class:`~xtr_security_two_factor.model.TrustedDevice` is enough
    for a deployment that needs nothing of its own. One that needs columns
    beside the browser names its own class here, and every trusted browser
    the second step stores is one of it. Kept in a database, the class is the
    application's to map, with
    :class:`~xtr_security_two_factor.persistence.mapping.TrustedDeviceMappingMixin`
    for the browser's columns; the stored repository reads and writes it, and
    the shipped table is left out.

    Attributes:
        classname: The class trusted browsers are, which must carry
            :class:`~xtr_security_two_factor.model.AbstractTrustedDevice`'s
            behaviour.

    Raises:
        InvalidConfigurationError: When ``classname`` does not derive from
            ``AbstractTrustedDevice``.
    """

    classname: type[AbstractTrustedDevice] = field(default=TrustedDevice)

    def __post_init__(self) -> None:
        """Refuse a class that is not a trusted browser."""
        _refuse_unless_a_trusted_device(self.classname)


def _refuse_unless_a_trusted_device(configured: object) -> None:
    """Refuse ``configured`` unless it is a class carrying a trusted browser's behaviour.

    Takes a plain object on purpose: the field's annotation says what a trusted
    browser class is, but a configuration is written in an application that
    may never be type-checked, so the guard has to be a real one.

    Raises:
        InvalidConfigurationError: When ``configured`` is not a subclass of
            ``AbstractTrustedDevice``.
    """
    if not isinstance(configured, type) or not issubclass(configured, AbstractTrustedDevice):
        raise InvalidConfigurationError(
            f'The setting "trusted_device.classname" is {configured!r}, which is not a subclass '
            f"of {AbstractTrustedDevice.__module__}.{AbstractTrustedDevice.__qualname__}; a "
            "trusted browser class carries that base's behaviour.",
        )
