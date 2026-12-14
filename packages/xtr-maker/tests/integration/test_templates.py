"""The makers' templates in an application: found through the jinja bundle's loader."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_console import ExitCode
from xtr_orm.bundle import OrmBundle

from tests.conftest import FIXTURES
from tests.support.temporary_app import TemporaryApp

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio

_ENTITY_COPY = "templates/bundles/maker/entity/entity.py.jinja"
"""Where an application keeps its copy of the entity template, under its project directory."""

_OWN_ENTITY = '''"""The application's own {{ class_name }}."""


class {{ class_name }}:
    """Written from the application's copy of the template."""
'''

_HEADER = "# Written from the application's copy of the template."

_WRAPPED_ENTITY = f'{_HEADER}\n{{% include "@!maker/entity/entity.py.jinja" %}}\n'
"""A copy adding a line above what the shipped template renders, reached by its bundle-only name."""


def _copy_entity_template(app: TemporaryApp, source: str) -> None:
    copy = app.project_dir / _ENTITY_COPY
    copy.parent.mkdir(parents=True)
    _ = copy.write_text(source, encoding="utf-8")


async def test_an_application_copy_of_a_template_replaces_the_shipped_one(tmp_path: Path) -> None:
    with TemporaryApp(tmp_path, bundles=(OrmBundle,)) as app:
        _copy_entity_template(app, _OWN_ENTITY)

        code, output = await app.run(["make:entity", "Tag", "-n"])

        written = app.read("entity/tag.py")
    assert code == ExitCode.SUCCESS, output
    assert written == (
        '"""The application\'s own Tag."""\n'
        "\n"
        "\n"
        "class Tag:\n"
        '    """Written from the application\'s copy of the template."""\n'
    )


async def test_the_bundle_only_name_reaches_the_shipped_template_behind_a_copy(
    tmp_path: Path,
) -> None:
    with TemporaryApp(tmp_path, bundles=(OrmBundle,)) as app:
        _copy_entity_template(app, _WRAPPED_ENTITY)

        code, output = await app.run(["make:entity", "Tag", "-n"])

        written = app.read("entity/tag.py")
    assert code == ExitCode.SUCCESS, output
    header, _, shipped = written.partition("\n")
    assert header == _HEADER
    assert shipped.startswith('"""The ``Tag`` entity."""\n')
    assert "class Tag(UUIDAuditBase):\n" in shipped


async def test_warming_the_shared_template_cache_leaves_what_a_maker_writes_unchanged(
    tmp_path: Path,
) -> None:
    with TemporaryApp(tmp_path) as app:
        warmed, warmup_output = await app.run(["cache:warmup"])
        compiled = list((app.project_dir / "var" / "cache" / "test" / "jinja").iterdir())

        code, output = await app.run(["make:command", "app:greet", "-n"])

        written = app.read("command/greet_command.py")
    # The shared environment compiled every template it reaches, the makers' among them.
    assert warmed == ExitCode.SUCCESS, warmup_output
    assert compiled
    assert code == ExitCode.SUCCESS, output
    assert written == (FIXTURES / "expected" / "command" / "greet_command.py.txt").read_text(
        encoding="utf-8"
    )
