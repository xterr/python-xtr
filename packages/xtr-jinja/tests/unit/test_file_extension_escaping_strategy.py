from __future__ import annotations

import pytest
from jinja2 import DictLoader, Environment

from xtr_jinja.file_extension_escaping_strategy import FileExtensionEscapingStrategy

_SOURCE = '{{ "<b>" }}'


def _environment() -> Environment:
    return Environment(
        loader=DictLoader({"a.html.j2": _SOURCE, "a.py.jinja": _SOURCE}),
        # The rule only trusts a literal True or select_autoescape; this strategy escapes
        # every template whose name it does not recognise.
        autoescape=FileExtensionEscapingStrategy.guess,  # noqa: S701
        enable_async=True,
    )


@pytest.mark.parametrize(
    "name",
    [
        "a.txt.j2",
        "a.py.jinja",
        "toolbar.css.j2",
        "a.js.j2",
        "a.json.j2",
        "a.css",
        "@web_profiler/toolbar.css.j2",
    ],
)
def test_guess_leaves_text_python_stylesheets_scripts_and_json_unescaped(name: str) -> None:
    assert FileExtensionEscapingStrategy.guess(name) is False


@pytest.mark.parametrize(
    "name",
    [
        "a.html.j2",
        "a.htm.jinja",
        "a.xhtml",
        "a.xml",
        "a.j2",
        "noext",
        "a.unknown.j2",
    ],
)
def test_guess_escapes_html_xml_and_anything_unrecognised(name: str) -> None:
    assert FileExtensionEscapingStrategy.guess(name) is True


def test_guess_escapes_a_template_built_from_a_string() -> None:
    assert FileExtensionEscapingStrategy.guess(None) is True


def test_guess_reads_the_extension_of_the_file_not_of_its_folder() -> None:
    assert FileExtensionEscapingStrategy.guess("notes.txt/readme.j2") is True


@pytest.mark.anyio
async def test_an_html_template_renders_its_output_escaped() -> None:
    template = _environment().get_template("a.html.j2")

    assert await template.render_async() == "&lt;b&gt;"


@pytest.mark.anyio
async def test_a_python_template_renders_its_output_unescaped() -> None:
    template = _environment().get_template("a.py.jinja")

    assert await template.render_async() == "<b>"
