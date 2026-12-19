from __future__ import annotations

import pytest

from tests.support.manifests import FLAT_MANIFEST, VITE_MANIFEST
from xtr_asset import FlatManifest, ManifestInterface, ViteManifest


@pytest.mark.parametrize(
    "manifest",
    [ViteManifest(VITE_MANIFEST, reload=False), FlatManifest(FLAT_MANIFEST, reload=False)],
    ids=["vite", "flat"],
)
def test_every_manifest_reader_is_recognised_as_a_manifest(manifest: object) -> None:
    assert isinstance(manifest, ManifestInterface)


def test_an_object_that_cannot_look_up_entries_is_not_a_manifest() -> None:
    assert not isinstance(object(), ManifestInterface)
