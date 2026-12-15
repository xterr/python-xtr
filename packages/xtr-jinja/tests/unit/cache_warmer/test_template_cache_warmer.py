from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

import jinja2
import pytest

from xtr_jinja.cache import SaltedFileSystemBytecodeCache
from xtr_jinja.cache_warmer import TemplateCacheWarmer
from xtr_jinja.loader import FilesystemLoader
from xtr_jinja.template_iterator import TemplateIterator

if TYPE_CHECKING:
    from collections.abc import Hashable
    from pathlib import Path

    from xtr_dependency_injection import ServiceLocator

pytestmark = pytest.mark.anyio


@final
class _Environments:
    """Hands out one environment under no qualifier, as a locator over it does, counting asks."""

    def __init__(self, environment: jinja2.Environment) -> None:
        self._environment = environment
        self.asked = 0

    async def get(self, name: Hashable, /) -> jinja2.Environment:
        assert name is None, f"only the unqualified environment is held, not {name!r}"
        self.asked += 1
        return self._environment

    def as_locator(self) -> ServiceLocator[jinja2.Environment]:
        return cast("ServiceLocator[jinja2.Environment]", cast("object", self))


def _templates(tmp_path: Path, files: dict[str, str]) -> FilesystemLoader:
    for name, source in files.items():
        _ = (tmp_path / "templates" / name).write_text(source, encoding="utf-8")
    return FilesystemLoader([str(tmp_path / "templates")])


def _environment(loader: FilesystemLoader, cache_dir: Path | None) -> jinja2.Environment:
    return jinja2.Environment(
        loader=loader,
        enable_async=True,
        autoescape=True,
        bytecode_cache=(
            None if cache_dir is None else SaltedFileSystemBytecodeCache(str(cache_dir), "salt")
        ),
    )


def _warmer(environment: _Environments, loader: FilesystemLoader) -> TemplateCacheWarmer:
    return TemplateCacheWarmer(environment.as_locator(), TemplateIterator(loader, ["*.j2"]))


def _compiled(cache_dir: Path) -> list[str]:
    return sorted(path.name for path in cache_dir.glob("__jinja2_*"))


@pytest.fixture(autouse=True)
def _template_directory(tmp_path: Path) -> None:
    (tmp_path / "templates").mkdir()


async def test_every_template_is_compiled_into_the_bytecode_cache(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {"a.html.j2": "a {{ x }}", "b.html.j2": "b", "c.md": "c"})
    cache_dir = tmp_path / "cache" / "jinja"
    warmer = _warmer(_Environments(_environment(loader, cache_dir)), loader)

    await warmer.warm_up(tmp_path / "cache")

    assert len(_compiled(cache_dir)) == 2


async def test_a_warmed_template_then_loads_without_compiling(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    loader = _templates(tmp_path, {"a.html.j2": "a"})
    cache_dir = tmp_path / "cache" / "jinja"
    await _warmer(_Environments(_environment(loader, cache_dir)), loader).warm_up(tmp_path)
    environment = _environment(loader, cache_dir)

    def refuse(*args: object, **kwargs: object) -> str:
        del args, kwargs
        raise AssertionError("compiled again")

    monkeypatch.setattr(environment, "compile", refuse)

    assert await environment.get_template("a.html.j2").render_async() == "a"


async def test_a_template_that_does_not_compile_is_skipped(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {"broken.html.j2": "{% if %}", "fine.html.j2": "fine"})
    cache_dir = tmp_path / "cache" / "jinja"
    warmer = _warmer(_Environments(_environment(loader, cache_dir)), loader)

    await warmer.warm_up(tmp_path / "cache")

    assert len(_compiled(cache_dir)) == 1


async def test_a_template_that_is_not_utf8_is_skipped(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {"fine.html.j2": "fine"})
    _ = (tmp_path / "templates" / "latin.html.j2").write_bytes(b"caf\xe9")
    cache_dir = tmp_path / "cache" / "jinja"
    warmer = _warmer(_Environments(_environment(loader, cache_dir)), loader)

    await warmer.warm_up(tmp_path / "cache")

    assert len(_compiled(cache_dir)) == 1


async def test_no_template_is_rendered(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {"a.html.j2": "{{ record() }}"})
    environment = _environment(loader, tmp_path / "cache" / "jinja")
    rendered: list[str] = []
    # The engine types its globals by its own; any value is one.
    cast("dict[str, object]", environment.globals)["record"] = lambda: rendered.append("a")

    await _warmer(_Environments(environment), loader).warm_up(tmp_path / "cache")

    assert rendered == []


async def test_an_environment_keeping_no_compiled_template_is_not_warmed(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {"a.html.j2": "a"})
    environment = _environment(loader, None)

    await _warmer(_Environments(environment), loader).warm_up(tmp_path / "cache")

    assert environment.cache is not None
    assert len(environment.cache) == 0


async def test_building_it_builds_no_environment(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {})
    environments = _Environments(_environment(loader, tmp_path / "cache"))

    _ = _warmer(environments, loader)

    assert environments.asked == 0


def test_it_is_optional(tmp_path: Path) -> None:
    loader = _templates(tmp_path, {})

    assert _warmer(_Environments(_environment(loader, None)), loader).is_optional()
