from __future__ import annotations

from pathlib import Path

import pytest

from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


def _file(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_bytes(b"asset")
    return path


def test_a_relative_path_is_found_in_an_asset_directory(tmp_path: Path) -> None:
    logo = _file(tmp_path / "assets" / "img" / "logo.png")

    formatter = AssetBaseDirFormatter(tmp_path, ["assets"])

    assert formatter.resolve("img/logo.png") == str(logo)


def test_a_relative_asset_directory_is_read_from_the_project_directory(tmp_path: Path) -> None:
    style = _file(tmp_path / "public" / "style.css")

    formatter = AssetBaseDirFormatter(tmp_path, ["public"])

    assert formatter.resolve(Path("style.css")) == str(style)


def test_an_absolute_asset_directory_is_read_as_it_is(tmp_path: Path) -> None:
    elsewhere = tmp_path / "shared"
    style = _file(elsewhere / "style.css")

    formatter = AssetBaseDirFormatter(tmp_path / "project", [str(elsewhere)])

    assert formatter.resolve("style.css") == str(style)


def test_the_first_asset_directory_holding_the_file_wins(tmp_path: Path) -> None:
    _ = _file(tmp_path / "theme" / "logo.png")
    _ = _file(tmp_path / "assets" / "logo.png")
    (tmp_path / "empty").mkdir()

    formatter = AssetBaseDirFormatter(tmp_path, ["empty", "theme", "assets"])

    assert formatter.resolve("logo.png") == str(tmp_path / "theme" / "logo.png")


def test_a_directory_named_as_the_asset_is_passed_over(tmp_path: Path) -> None:
    (tmp_path / "first" / "logo.png").mkdir(parents=True)
    logo = _file(tmp_path / "second" / "logo.png")

    formatter = AssetBaseDirFormatter(tmp_path, ["first", "second"])

    assert formatter.resolve("logo.png") == str(logo)


def test_an_absolute_path_is_kept_as_it_is(tmp_path: Path) -> None:
    logo = _file(tmp_path / "elsewhere" / "logo.png")

    formatter = AssetBaseDirFormatter(tmp_path, ["assets"])

    assert formatter.resolve(logo) == str(logo)


@pytest.mark.parametrize("url", ["https://cdn.example.com/logo.png", "http://example.com/a.css"])
def test_a_url_is_kept_as_it_is_without_reading_anything(tmp_path: Path, url: str) -> None:
    formatter = AssetBaseDirFormatter(tmp_path / "missing", [])

    assert formatter.resolve(url) == url


def test_a_relative_path_in_no_asset_directory_is_refused_naming_where_it_was_looked_for(
    tmp_path: Path,
) -> None:
    formatter = AssetBaseDirFormatter(tmp_path, ["assets", "/srv/shared"])

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'logo\.png'.*assets.*/srv/shared"):
        _ = formatter.resolve("logo.png")


def test_a_relative_path_with_no_asset_directory_configured_is_refused_saying_so(
    tmp_path: Path,
) -> None:
    formatter = AssetBaseDirFormatter(tmp_path, [])

    with pytest.raises(InvalidBuilderConfigurationError, match="no asset directory"):
        _ = formatter.resolve("logo.png")


def test_an_absolute_path_to_no_file_is_refused_naming_it(tmp_path: Path) -> None:
    missing = tmp_path / "missing.png"

    with pytest.raises(InvalidBuilderConfigurationError, match=r"missing\.png"):
        _ = AssetBaseDirFormatter(tmp_path, ["."]).resolve(missing)


def test_making_a_formatter_reads_nothing(tmp_path: Path) -> None:
    formatter = AssetBaseDirFormatter(tmp_path / "not" / "there", ["assets"])

    assert isinstance(formatter, AssetBaseDirFormatter)
