from __future__ import annotations

import pytest

from xtr_csp.bundle import CrossOriginIsolationConfig, CrossOriginPathConfig
from xtr_csp.exception import InvalidConfigurationError


def test_it_builds_with_no_arguments_and_isolates_no_path() -> None:
    assert dict(CrossOriginIsolationConfig().paths) == {}


def test_it_keeps_each_path_in_the_order_given() -> None:
    config = CrossOriginIsolationConfig(
        paths={
            "^/app": CrossOriginPathConfig(coop="same-origin"),
            "^/": CrossOriginPathConfig(corp="same-site"),
        }
    )

    assert list(config.paths) == ["^/app", "^/"]


def test_a_path_that_is_not_a_regular_expression_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as caught:
        _ = CrossOriginIsolationConfig(paths={"^/(app": CrossOriginPathConfig(coop="same-origin")})

    assert caught.value.setting == "cross_origin_isolation.paths"
    assert "^/(app" in caught.value.reason
