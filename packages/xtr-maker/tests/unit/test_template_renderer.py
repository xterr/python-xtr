"""Unit tests for :class:`xtr_maker.TemplateRenderer`."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from jinja2 import TemplateNotFound, UndefinedError
from xtr_jinja import FilesystemLoader

from tests.conftest import FIXTURES
from xtr_maker import GeneratedSourceError, MakerError, TemplateRenderer

if TYPE_CHECKING:
    from pathlib import Path

_TEMPLATES = str(FIXTURES / "templates")


def _renderer(*copies: Path) -> TemplateRenderer:
    """A renderer reading ``@maker/`` from ``copies`` first, then from the fixture templates."""
    loader = FilesystemLoader()
    for directory in copies:
        loader.add_path(str(directory), "maker")
    loader.add_path(_TEMPLATES, "maker")
    return TemplateRenderer(loader)


def test_a_template_renders_with_blocks_trimmed_and_its_trailing_newline_kept() -> None:
    rendered = _renderer().render("@maker/greeting.txt.jinja", {"name": "Ada", "loud": False})

    assert rendered == "Hello Ada.\n"


def test_nothing_is_escaped() -> None:
    rendered = _renderer().render("@maker/greeting.txt.jinja", {"name": "<b>", "loud": False})

    assert rendered == "Hello <b>.\n"


def test_python_source_that_parses_is_returned() -> None:
    rendered = _renderer().render("@maker/function.py.jinja", {"name": "go"})

    assert rendered == "def go() -> None:\n    return None\n"


def test_python_source_that_does_not_parse_is_refused_naming_the_template() -> None:
    with pytest.raises(GeneratedSourceError) as raised:
        _ = _renderer().render("@maker/function.py.jinja", {"name": "not valid"})

    assert raised.value.template == "@maker/function.py.jinja"
    assert raised.value.line == 1
    assert isinstance(raised.value, MakerError)


def test_a_value_the_template_reads_but_was_not_given_is_an_error() -> None:
    with pytest.raises(UndefinedError):
        _ = _renderer().render("@maker/greeting.txt.jinja", {"loud": False})


def test_a_directory_searched_first_replaces_a_template_of_the_same_name(tmp_path: Path) -> None:
    _ = (tmp_path / "greeting.txt.jinja").write_text("Hi {{ name }}\n", encoding="utf-8")

    rendered = _renderer(tmp_path).render("@maker/greeting.txt.jinja", {"name": "Ada"})

    assert rendered == "Hi Ada\n"


def test_a_template_no_directory_holds_is_not_found() -> None:
    with pytest.raises(TemplateNotFound):
        _ = _renderer().render("@maker/nowhere.py.jinja", {})
