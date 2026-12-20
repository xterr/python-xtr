from __future__ import annotations

import pytest

from tests.support.manifests import VITE_MANIFEST
from xtr_asset import (
    EmptyVersionStrategy,
    ManifestVersionStrategy,
    StaticVersionStrategy,
    VersionStrategyInterface,
    ViteManifest,
)


@pytest.mark.parametrize(
    "strategy",
    [
        EmptyVersionStrategy(),
        StaticVersionStrategy("v1"),
        ManifestVersionStrategy(ViteManifest(VITE_MANIFEST, reload=False)),
    ],
    ids=["empty", "static", "manifest"],
)
def test_every_strategy_is_recognised_as_a_version_strategy(strategy: object) -> None:
    assert isinstance(strategy, VersionStrategyInterface)


def test_an_object_that_cannot_version_a_path_is_not_a_version_strategy() -> None:
    assert not isinstance(object(), VersionStrategyInterface)
