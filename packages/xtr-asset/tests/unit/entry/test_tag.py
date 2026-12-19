from __future__ import annotations

import pytest
from markupsafe import Markup

from xtr_asset import InvalidArgumentError
from xtr_asset.entry import Tag


def test_a_script_loads_its_url_as_a_module() -> None:
    tag = Tag("script", "/build/assets/main-A1.js", {})

    assert tag.render() == '<script type="module" src="/build/assets/main-A1.js"></script>'


def test_a_stylesheet_links_its_url() -> None:
    tag = Tag("stylesheet", "/build/assets/main-A1.css", {})

    assert tag.render() == '<link rel="stylesheet" href="/build/assets/main-A1.css">'


def test_a_module_preload_links_its_url() -> None:
    tag = Tag("modulepreload", "/build/assets/vendor-C3.js", {})

    assert tag.render() == '<link rel="modulepreload" href="/build/assets/vendor-C3.js">'


def test_it_is_markup_a_template_writes_unescaped() -> None:
    assert type(Tag("script", "/a.js", {}).render()) is Markup


def test_the_attributes_follow_the_url_in_order() -> None:
    tag = Tag("script", "/a.js", {"integrity": "sha384-X", "crossorigin": "anonymous"})

    assert tag.render() == (
        '<script type="module" src="/a.js" integrity="sha384-X" crossorigin="anonymous"></script>'
    )


def test_a_true_attribute_is_written_bare() -> None:
    assert Tag("script", "/a.js", {"async": True}).render() == (
        '<script type="module" src="/a.js" async></script>'
    )


def test_a_false_or_none_attribute_is_left_out() -> None:
    assert Tag("stylesheet", "/a.css", {"disabled": False, "media": None}).render() == (
        '<link rel="stylesheet" href="/a.css">'
    )


def test_every_value_is_escaped() -> None:
    tag = Tag("stylesheet", '/a.css?x="1"&y=<2>', {"title": "\"'><script>"})

    assert tag.render() == (
        '<link rel="stylesheet" href="/a.css?x=&#34;1&#34;&amp;y=&lt;2&gt;"'
        ' title="&#34;&#39;&gt;&lt;script&gt;">'
    )


def test_the_attributes_saying_what_the_tag_is_cannot_be_replaced() -> None:
    tag = Tag("script", "/a.js", {"type": "text/plain", "src": "/evil.js", "id": "app"})

    assert tag.render() == '<script type="module" src="/a.js" id="app"></script>'


@pytest.mark.parametrize("name", ["", "on load", 'a"b', "a>b", "a/b", "a=b", "a\x00b"])
def test_an_attribute_name_markup_could_break_out_of_is_refused(name: str) -> None:
    with pytest.raises(InvalidArgumentError, match="attribute name"):
        _ = Tag("script", "/a.js", {name: "x"})
