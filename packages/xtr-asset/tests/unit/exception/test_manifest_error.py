from __future__ import annotations

from pathlib import Path

import pytest

from xtr_asset import AssetError, ManifestError


def test_it_names_the_manifest_and_what_is_wrong_with_it() -> None:
    error = ManifestError(Path("dist/manifest.json"), "it is not valid JSON")

    assert str(error) == 'Cannot read the manifest "dist/manifest.json": it is not valid JSON.'


def test_without_a_file_it_says_there_is_no_manifest_to_read() -> None:
    error = ManifestError(None, 'the "static" asset package has none')

    assert str(error) == 'No manifest to read: the "static" asset package has none.'


def test_it_keeps_what_it_reports_for_a_caller_to_read() -> None:
    error = ManifestError(Path("dist/manifest.json"), "it is not valid JSON")

    assert (error.path, error.reason) == (Path("dist/manifest.json"), "it is not valid JSON")


def test_it_is_caught_as_an_asset_error() -> None:
    with pytest.raises(AssetError):
        raise ManifestError(Path("dist/manifest.json"), "it is not valid JSON")
