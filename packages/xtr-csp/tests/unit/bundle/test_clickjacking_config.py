from __future__ import annotations

import pytest

from xtr_csp.bundle import ClickjackingConfig
from xtr_csp.exception import InvalidConfigurationError


def test_it_builds_with_no_arguments_and_protects_no_path() -> None:
    assert dict(ClickjackingConfig().paths) == {}


def test_it_keeps_each_path_in_the_order_given() -> None:
    config = ClickjackingConfig(paths={"^/embed": "ALLOW", "^/": "DENY"})

    assert list(config.paths.items()) == [("^/embed", "ALLOW"), ("^/", "DENY")]


def test_a_path_that_is_not_a_regular_expression_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = ClickjackingConfig(paths={"^/[": "DENY"})

    assert caught.value.setting == "clickjacking.paths"
    assert "^/[" in caught.value.reason


def test_a_value_the_header_does_not_take_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        # A configuration written by hand, which no type checker may have read.
        _ = ClickjackingConfig(paths={"^/": "deny"})  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]

    assert caught.value.setting == "clickjacking.paths"
    assert "deny" in caught.value.reason


@pytest.mark.parametrize(
    "option",
    ["DENY\r\nSet-Cookie: x=1", "DENY, SAMEORIGIN", "DENY;"],
    ids=["line", "comma", "semi"],
)
def test_a_value_a_header_cannot_carry_is_refused(option: str) -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        # A configuration written by hand, which no type checker may have read.
        _ = ClickjackingConfig(paths={"^/": option})  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]

    assert caught.value.setting == "clickjacking.paths"
