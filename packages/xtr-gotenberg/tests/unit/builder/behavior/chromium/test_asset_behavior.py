from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from pathlib import Path


def _assets(tmp_path: Path, *names: str) -> ChromiumBuilder:
    """A builder finding assets in ``tmp_path``, each of ``names`` a file there."""
    for name in names:
        asset = tmp_path / name
        asset.parent.mkdir(parents=True, exist_ok=True)
        _ = asset.write_bytes(name.encode())
    return chromium_builder(assets_directory=tmp_path)


def _sent(builder: ChromiumBuilder) -> tuple[MultipartFile, ...]:
    files = builder.build_payload().body.get("files", ())
    assert isinstance(files, tuple)
    return files


def test_assets_are_found_in_the_asset_directories_and_sent_under_their_names(
    tmp_path: Path,
) -> None:
    builder = _assets(tmp_path, "img/logo.png", "style.css").assets("img/logo.png", "style.css")

    assert _sent(builder) == (
        MultipartFile(tmp_path / "img" / "logo.png", "logo.png"),
        MultipartFile(tmp_path / "style.css", "style.css"),
    )


def test_an_asset_may_be_given_by_its_absolute_path(tmp_path: Path) -> None:
    logo = tmp_path / "logo.png"

    builder = _assets(tmp_path, "logo.png").assets(logo)

    assert _sent(builder) == (MultipartFile(logo, "logo.png"),)


def test_assets_given_again_take_the_place_of_those_given_before(tmp_path: Path) -> None:
    builder = _assets(tmp_path, "logo.png", "style.css").assets("logo.png").assets("style.css")

    assert [file.filename for file in _sent(builder)] == ["style.css"]


def test_no_asset_given_sends_none(tmp_path: Path) -> None:
    builder = _assets(tmp_path, "logo.png").assets("logo.png").assets()

    assert builder.build_payload().body == {}


def test_add_asset_adds_to_the_assets_given_before(tmp_path: Path) -> None:
    builder = _assets(tmp_path, "logo.png", "style.css").assets("logo.png").add_asset("style.css")

    assert [file.filename for file in _sent(builder)] == ["logo.png", "style.css"]


def test_an_asset_given_twice_is_sent_once(tmp_path: Path) -> None:
    builder = _assets(tmp_path, "logo.png").assets("logo.png", "logo.png").add_asset("logo.png")

    assert len(_sent(builder)) == 1


def test_two_assets_of_one_name_are_refused_naming_it(tmp_path: Path) -> None:
    builder = _assets(tmp_path, "light/logo.png", "dark/logo.png").add_asset("light/logo.png")

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'logo\.png'"):
        _ = builder.add_asset("dark/logo.png")


def test_an_asset_that_cannot_be_found_is_refused_and_the_assets_before_are_kept(
    tmp_path: Path,
) -> None:
    builder = _assets(tmp_path, "logo.png").assets("logo.png")

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'font\.woff2'"):
        _ = builder.assets("logo.png", "font.woff2")

    assert [file.filename for file in _sent(builder)] == ["logo.png"]


def test_an_asset_given_as_a_url_is_refused_pointing_at_what_loads_one(tmp_path: Path) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"URL.*download_from\(\)"):
        _ = _assets(tmp_path).add_asset("https://cdn.example.com/logo.png")


def test_assets_are_no_option_an_application_configures() -> None:
    nodes = ChromiumBuilder.configuration_nodes()

    assert {"assets", "add_asset"}.isdisjoint(nodes)


def test_assets_and_add_asset_hand_back_the_builder(tmp_path: Path) -> None:
    builder = _assets(tmp_path, "logo.png")

    assert (builder.assets("logo.png"), builder.add_asset("logo.png")) == (builder, builder)
