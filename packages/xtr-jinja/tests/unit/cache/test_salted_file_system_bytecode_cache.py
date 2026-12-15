from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest

from xtr_jinja.cache import SaltedFileSystemBytecodeCache, environment_salt

if TYPE_CHECKING:
    from pathlib import Path

    from jinja2.bccache import Bucket

_SOURCE = "{% if true %}\nhello{% endif %}"
_ENVIRONMENT = jinja2.Environment(autoescape=True)


def _bucket(cache: SaltedFileSystemBytecodeCache, name: str = "page.txt") -> Bucket:
    return cache.get_bucket(_ENVIRONMENT, name, None, _SOURCE)


def _dump(cache: SaltedFileSystemBytecodeCache) -> None:
    bucket = _bucket(cache)
    bucket.code = compile("greeting = 'hello'", "page.txt", "exec")
    cache.set_bucket(bucket)


def _environment(directory: Path, *, trim_blocks: bool) -> jinja2.Environment:
    salt = environment_salt(
        enable_async=True,
        options={"trim_blocks": trim_blocks},
        autoescape_id="True",
        code_generator="jinja2.compiler.CodeGenerator",
        extensions=(),
        callables=(),
    )
    return jinja2.Environment(
        loader=jinja2.DictLoader({"page.txt": _SOURCE}),
        bytecode_cache=SaltedFileSystemBytecodeCache(str(directory), salt),
        autoescape=True,
        enable_async=True,
        trim_blocks=trim_blocks,
    )


def _files(directory: Path) -> dict[str, int]:
    return {entry.name: entry.stat().st_ino for entry in directory.iterdir()}


def test_different_salts_give_the_same_template_different_keys(tmp_path: Path) -> None:
    first = SaltedFileSystemBytecodeCache(str(tmp_path), "a")
    second = SaltedFileSystemBytecodeCache(str(tmp_path), "b")

    assert first.get_cache_key("page.txt") != second.get_cache_key("page.txt")


def test_the_same_salt_gives_the_same_template_the_same_key(tmp_path: Path) -> None:
    first = SaltedFileSystemBytecodeCache(str(tmp_path), "a")
    second = SaltedFileSystemBytecodeCache(str(tmp_path), "a")

    assert first.get_cache_key("page.txt", "/app/page.txt") == second.get_cache_key(
        "page.txt", "/app/page.txt"
    )


@pytest.mark.parametrize(
    ("name", "filename"),
    [
        pytest.param("other.txt", None, id="name"),
        pytest.param("page.txt", "/app/page.txt", id="filename"),
    ],
)
def test_the_key_still_tells_templates_apart(
    tmp_path: Path, name: str, filename: str | None
) -> None:
    cache = SaltedFileSystemBytecodeCache(str(tmp_path), "a")

    assert cache.get_cache_key(name, filename) != cache.get_cache_key("page.txt")


def test_building_it_creates_no_directory(tmp_path: Path) -> None:
    _ = SaltedFileSystemBytecodeCache(str(tmp_path / "jinja"), "a")

    assert not (tmp_path / "jinja").exists()


def test_loading_before_anything_was_written_creates_no_directory(tmp_path: Path) -> None:
    cache = SaltedFileSystemBytecodeCache(str(tmp_path / "jinja"), "a")

    _ = _bucket(cache)

    assert not (tmp_path / "jinja").exists()


def test_the_first_dump_creates_the_directory_and_its_parents(tmp_path: Path) -> None:
    directory = tmp_path / "cache" / "jinja"
    cache = SaltedFileSystemBytecodeCache(str(directory), "a")

    _dump(cache)

    assert directory.is_dir()


def test_a_cache_loads_the_code_its_own_salt_wrote(tmp_path: Path) -> None:
    _dump(SaltedFileSystemBytecodeCache(str(tmp_path), "a"))

    loaded = _bucket(SaltedFileSystemBytecodeCache(str(tmp_path), "a"))

    assert loaded.code == compile("greeting = 'hello'", "page.txt", "exec")


def test_a_cache_never_loads_the_code_another_salt_wrote(tmp_path: Path) -> None:
    _dump(SaltedFileSystemBytecodeCache(str(tmp_path), "a"))

    loaded = _bucket(SaltedFileSystemBytecodeCache(str(tmp_path), "b"))

    assert loaded.code is None


def test_clearing_before_anything_was_written_does_nothing(tmp_path: Path) -> None:
    cache = SaltedFileSystemBytecodeCache(str(tmp_path / "jinja"), "a")

    cache.clear()

    assert not (tmp_path / "jinja").exists()


def test_clearing_removes_what_was_written(tmp_path: Path) -> None:
    cache = SaltedFileSystemBytecodeCache(str(tmp_path), "a")
    _dump(cache)

    cache.clear()

    assert list(tmp_path.iterdir()) == []


@pytest.mark.anyio
async def test_rendering_again_with_the_same_settings_loads_the_compiled_template(
    tmp_path: Path,
) -> None:
    _ = await _environment(tmp_path, trim_blocks=True).get_template("page.txt").render_async()
    written = _files(tmp_path)

    _ = await _environment(tmp_path, trim_blocks=True).get_template("page.txt").render_async()

    assert _files(tmp_path) == written


@pytest.mark.anyio
async def test_changing_an_option_renders_with_it_from_a_shared_directory(tmp_path: Path) -> None:
    _ = await _environment(tmp_path, trim_blocks=False).get_template("page.txt").render_async()

    rendered = (
        await _environment(tmp_path, trim_blocks=True).get_template("page.txt").render_async()
    )

    assert rendered == "hello"
