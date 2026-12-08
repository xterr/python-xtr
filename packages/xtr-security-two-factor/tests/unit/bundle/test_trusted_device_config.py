"""Which class a deployment's trusted browsers are."""

from __future__ import annotations

import re
from typing import cast, final

import pytest

from xtr_security_two_factor.bundle.trusted_device_config import TrustedDeviceConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.model.trusted_device import TrustedDevice


@final
class _OwnTrustedDevice(AbstractTrustedDevice):
    """An application's own trusted browser class."""


def test_the_shipped_trusted_browser_is_the_default() -> None:
    assert TrustedDeviceConfig().classname is TrustedDevice


def test_a_trusted_browser_class_of_the_applications_own_is_kept() -> None:
    assert TrustedDeviceConfig(classname=_OwnTrustedDevice).classname is _OwnTrustedDevice


def test_a_class_that_is_no_trusted_browser_is_refused_naming_the_setting() -> None:
    named = cast("type[AbstractTrustedDevice]", object)

    with pytest.raises(InvalidConfigurationError, match=re.escape('"trusted_device.classname"')):
        _ = TrustedDeviceConfig(classname=named)


def test_something_that_is_no_class_is_refused() -> None:
    named = cast("type[AbstractTrustedDevice]", "TrustedDevice")

    with pytest.raises(InvalidConfigurationError, match="AbstractTrustedDevice"):
        _ = TrustedDeviceConfig(classname=named)
