"""Where trusted browsers are read, listed, written, rotated and swept."""

from __future__ import annotations

from xtr_security_two_factor.repository.in_memory.trusted_device_repository import (
    TrustedDeviceRepository,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)


def test_the_in_process_repository_answers_to_it() -> None:
    assert isinstance(TrustedDeviceRepository(), TrustedDeviceRepositoryInterface)


def test_an_object_storing_nothing_does_not() -> None:
    assert not isinstance(object(), TrustedDeviceRepositoryInterface)
