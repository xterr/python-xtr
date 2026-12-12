"""The dev commands run under a console, built with the services a test hands over."""

from __future__ import annotations

import pytest
from xtr_console import CommandTester

from tests.support.dev_commands import Untouchable, dev_command_tester


def test_a_command_tester_is_made_for_the_command_named() -> None:
    assert isinstance(dev_command_tester("webauthn:dev:assert", {}), CommandTester)


def test_an_untouchable_service_fails_when_used() -> None:
    with pytest.raises(AssertionError, match="store was touched: find"):
        _ = Untouchable("store").find
