"""Every template a package ships names templates that exist.

A template reaches another by name — ``{% extends %}``, ``{% include %}``, ``{% import %}``,
``{% from %}`` — and the name is resolved only once a page renders. A bundle's templates are
the namespace named after the bundle, ``@<bundle name>/<path>`` (``@!<bundle name>/<path>``
for the bundle's own copy alone), read from the ``templates`` folder of the package the
bundle ships in, as the kernel publishes it. A name of a bundle that does not exist, a file
that moved, or a name in a form no namespace has fails here, not on the page rendering it.
A name without a namespace is read from the ``templates`` folder the template ships in.
"""

from __future__ import annotations

from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Final

import jinja2
import jinja2.meta
import pytest
from xtr_dependency_injection.bundle import installed_bundles

if TYPE_CHECKING:
    from collections.abc import Mapping

_ROOT: Final = Path(__file__).resolve().parents[1]
_SUFFIXES: Final = frozenset({".j2", ".jinja"})
_TEMPLATES: Final = "templates"
_WEB_PROFILER: Final = (
    _ROOT / "packages/xtr-web-profiler/src/xtr_web_profiler/templates/profiler/layout.html.j2"
)


@cache
def _namespaces() -> Mapping[str, Path]:
    """Return the templates folder of every bundle an installed package advertises, by name."""
    return {
        bundle.metadata().name: Path(bundle().get_path()) / _TEMPLATES
        for bundle in installed_bundles()
    }


def _shipped() -> list[Path]:
    """Return every template file a package ships in its source."""
    return sorted(
        path
        for path in _ROOT.glob("packages/*/src/**/*")
        if path.suffix in _SUFFIXES and path.is_file()
    )


def _unreachable(source: str, shipped_at: Path) -> list[str]:
    """Return every name ``source``, shipped at ``shipped_at``, reaches and no file is for.

    A name built as the template runs is not known ahead and is left out.
    """
    parsed = jinja2.Environment(autoescape=True).parse(source)
    names = jinja2.meta.find_referenced_templates(parsed)
    return [name for name in names if name is not None and _target(name, shipped_at) is None]


def _target(name: str, shipped_at: Path) -> Path | None:
    """Return the file ``name`` resolves to for a template shipped at ``shipped_at``, if any."""
    if name.startswith("@"):
        namespace, separator, path = name[1:].partition("/")
        folder = _namespaces().get(namespace.removeprefix("!"))
    else:
        separator, path = "/", name
        folder = next((parent for parent in shipped_at.parents if parent.name == _TEMPLATES), None)
    if folder is None or not separator or not path:
        return None
    candidate = folder / path
    return candidate if candidate.is_file() else None


@pytest.mark.parametrize(
    "template", _shipped(), ids=lambda path: str(Path(path).relative_to(_ROOT / "packages"))
)
def test_every_name_a_shipped_template_reaches_is_a_template_of_its_namespace(
    template: Path,
) -> None:
    assert _unreachable(template.read_text(encoding="utf-8"), template) == []


def test_a_name_in_a_namespace_no_bundle_has_is_caught() -> None:
    source = '{% include "@nope/x.html.j2" %}'

    assert _unreachable(source, _WEB_PROFILER) == ["@nope/x.html.j2"]


def test_a_name_of_the_package_rather_than_the_bundle_is_caught() -> None:
    source = '{% from "@xtr_web_profiler/profiler/toolbar_item.html.j2" import toolbar_item %}'

    assert _unreachable(source, _WEB_PROFILER) == [
        "@xtr_web_profiler/profiler/toolbar_item.html.j2"
    ]


def test_a_file_the_bundle_does_not_ship_is_caught() -> None:
    source = '{% extends "@web_profiler/profiler/gone.html.j2" %}'

    assert _unreachable(source, _WEB_PROFILER) == ["@web_profiler/profiler/gone.html.j2"]


def test_a_namespace_with_no_path_is_caught() -> None:
    source = '{% include "@web_profiler" %}'

    assert _unreachable(source, _WEB_PROFILER) == ["@web_profiler"]


def test_the_bundles_own_copy_and_a_name_without_a_namespace_are_reached() -> None:
    source = (
        '{% include "@!web_profiler/profiler/base.html.j2" %}'
        '{% include "profiler/base.html.j2" %}'
        '{% include "profiler/gone.html.j2" %}'
    )

    assert _unreachable(source, _WEB_PROFILER) == ["profiler/gone.html.j2"]
