from __future__ import annotations

from typing import TYPE_CHECKING, final

import pytest
from jinja2 import UndefinedError
from xtr_http_kernel.data_collector import DataCollectorTemplates
from xtr_http_kernel.profiler import FileProfilerStorage, Profile, Profiler

from tests.support.environment import environment
from xtr_web_profiler import TemplateManager, TemplateNotFoundError

if TYPE_CHECKING:
    from pathlib import Path

    from xtr_http_kernel.data_collector import ProfiledRequest

_REDIRECT = "@web_profiler/profiler/toolbar_redirect.html.j2"


@final
class _Collector:
    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    def collect(self, profiled: ProfiledRequest) -> dict[str, object]:
        del profiled
        return {}


def _manager(*entries: tuple[str, str]) -> TemplateManager:
    return TemplateManager(environment(), DataCollectorTemplates(entries))


def _profiler(tmp_path: Path, *names: str) -> Profiler:
    return Profiler(FileProfilerStorage(tmp_path), [_Collector(name) for name in names])


def test_a_panel_is_shown_when_its_collector_is_registered_and_kept_data(tmp_path: Path) -> None:
    manager = _manager(
        ("memory", "@web_profiler/collector/memory.html.j2"),
        ("ajax", "@web_profiler/collector/ajax.html.j2"),
        ("gone", "@web_profiler/collector/ajax.html.j2"),
    )
    profile = Profile("abc", collectors={"memory": {}, "gone": {}})

    names = manager.get_names(profile, _profiler(tmp_path, "memory", "ajax"))

    assert names == [("memory", "@web_profiler/collector/memory.html.j2")]


def test_a_collector_naming_a_missing_template_is_refused(tmp_path: Path) -> None:
    manager = _manager(("orm", "@web_profiler/collector/orm.html.j2"))

    with pytest.raises(TemplateNotFoundError, match='"orm"') as caught:
        _ = manager.get_names(Profile("abc", collectors={"orm": {}}), _profiler(tmp_path, "orm"))

    assert caught.value.template == "@web_profiler/collector/orm.html.j2"


@pytest.mark.anyio
async def test_a_block_the_template_lacks_renders_empty() -> None:
    manager = _manager()

    html = await manager.render_block("@web_profiler/profiler/toolbar_item.html.j2", "panel", {})

    assert html == ""


@pytest.mark.anyio
async def test_a_page_renders_with_its_values_escaped() -> None:
    manager = _manager()

    page = await manager.render(_REDIRECT, {"location": "<b>", "status_code": 302, "toolbar": ""})

    assert 'href="&lt;b&gt;"' in page


@pytest.mark.anyio
async def test_an_undefined_name_fails_a_page_though_the_environment_renders_it_empty() -> None:
    manager = _manager()

    with pytest.raises(UndefinedError, match="location"):
        _ = await manager.render(_REDIRECT, {"status_code": 302, "toolbar": ""})


@pytest.mark.anyio
async def test_an_undefined_name_fails_a_block() -> None:
    manager = _manager()

    with pytest.raises(UndefinedError, match="collector"):
        _ = await manager.render_block("@web_profiler/collector/memory.html.j2", "toolbar", {})


@pytest.mark.anyio
async def test_the_environment_it_renders_through_stays_lenient() -> None:
    shared = environment()
    _ = TemplateManager(shared, DataCollectorTemplates())

    page = await shared.get_template(_REDIRECT).render_async(status_code=302, toolbar="")

    assert 'href=""' in page


@pytest.mark.anyio
async def test_a_page_escapes_whatever_escaping_the_application_chose() -> None:
    unescaping = environment()
    unescaping.autoescape = False
    manager = TemplateManager(unescaping, DataCollectorTemplates(()))

    html = await manager.render(_REDIRECT, {"location": "<b>", "status_code": 302, "toolbar": ""})

    assert "<b>" not in html
    assert "&lt;b&gt;" in html


@pytest.mark.anyio
async def test_a_page_the_environment_loaded_first_is_still_escaped_and_strict() -> None:
    unescaping = environment()
    unescaping.autoescape = False
    _ = unescaping.get_template(_REDIRECT)
    manager = TemplateManager(unescaping, DataCollectorTemplates(()))

    html = await manager.render(_REDIRECT, {"location": "<b>", "status_code": 302, "toolbar": ""})

    assert "&lt;b&gt;" in html
    with pytest.raises(UndefinedError):
        _ = await manager.render(_REDIRECT, {"location": "/", "status_code": 302})
