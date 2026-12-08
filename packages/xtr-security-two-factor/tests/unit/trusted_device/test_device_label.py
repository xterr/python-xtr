"""What a user is shown for a browser they trusted."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.trusted_device._device_label import device_label


@pytest.mark.parametrize(
    ("user_agent", "label"),
    [
        (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) Gecko/20100101 Firefox/133.0",
            "Firefox on macOS",
        ),
        (
            (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0 Safari/537.36 Edg/131.0"
            ),
            "Edge on Windows",
        ),
        (
            "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/131.0 Mobile Safari/537.36",
            "Chrome on Android",
        ),
        (
            (
                "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 "
                "Version/18.1 Mobile/15E148 Safari/604.1"
            ),
            "Safari on iOS",
        ),
    ],
    ids=["firefox-macos", "edge-windows", "chrome-android", "safari-ios"],
)
def test_a_known_browser_is_named_with_its_system(user_agent: str, label: str) -> None:
    assert device_label(user_agent) == label


def test_a_known_system_alone_is_named() -> None:
    assert device_label("SomeClient/1.0 (X11; Linux x86_64)") == "Linux"


def test_an_unknown_user_agent_is_shown_shortened() -> None:
    assert device_label("x" * 100) == "x" * 64


@pytest.mark.parametrize("user_agent", ["", "   "], ids=["empty", "blank"])
def test_no_user_agent_is_no_label(user_agent: str) -> None:
    assert device_label(user_agent) is None
