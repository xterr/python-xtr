from __future__ import annotations

import os
from typing import TYPE_CHECKING

import jinja2
import pytest
from xtr_translation import ExtractorInterface, IdentityTranslator, MessageCatalogue
from xtr_translation.exception import InvalidArgumentError

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension.translation_extension import TranslationExtension
from xtr_jinja.translation import TemplateExtractor

if TYPE_CHECKING:
    from pathlib import Path


def _extractor(prefix: str = "") -> TemplateExtractor:
    environment = create_environment(
        EnvironmentOptions(),
        jinja2.DictLoader({}),
        [TranslationExtension(IdentityTranslator())],
        {},
    )
    return TemplateExtractor(environment, ("*.j2", "*.jinja"), prefix)


def _extracted(resource: Path | list[Path], prefix: str = "") -> dict[str, dict[str, str]]:
    catalogue = MessageCatalogue("en")
    _extractor(prefix).extract(resource, catalogue)
    return catalogue.all()


def _write(path: Path, source: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    _ = path.write_text(source, encoding="utf-8")
    return path


def test_it_is_an_extractor() -> None:
    assert isinstance(_extractor(), ExtractorInterface)


def test_it_finds_the_messages_of_filters_functions_and_tags_with_their_domains(
    tmp_path: Path,
) -> None:
    template = _write(
        tmp_path / "page.html.j2",
        "{{ 'filtered'|trans(domain='shop') }}{{ t('made', {}, 'admin')|trans }}"
        "{% trans from 'mail' %}  tagged  {% endtrans %}",
    )

    assert _extracted(template) == {
        "shop": {"filtered": "filtered"},
        "admin": {"made": "made"},
        "mail": {"tagged": "tagged"},
    }


def test_a_message_without_a_domain_is_in_the_default_one(tmp_path: Path) -> None:
    template = _write(
        tmp_path / "page.html.j2",
        "{{ 'one'|trans }}{{ t(message='two')|trans }}{% trans %}three{% endtrans %}",
    )

    assert _extracted(template) == {"messages": {"one": "one", "two": "two", "three": "three"}}


def test_the_default_domain_of_the_template_is_read(tmp_path: Path) -> None:
    template = _write(
        tmp_path / "page.html.j2",
        "{% trans_default_domain 'admin' %}{{ 'one'|trans }}{% trans %}two{% endtrans %}",
    )

    assert _extracted(template) == {"admin": {"one": "one", "two": "two"}}


def test_joined_text_is_one_message(tmp_path: Path) -> None:
    template = _write(tmp_path / "page.html.j2", "{{ ('Hello ' ~ 'world')|trans }}")

    assert _extracted(template) == {"messages": {"Hello world": "Hello world"}}


def test_a_message_or_a_domain_computed_as_the_template_runs_is_not_known(
    tmp_path: Path,
) -> None:
    template = _write(
        tmp_path / "page.html.j2",
        "{{ name|trans }}{{ ('Hi ' ~ name)|trans }}{{ t(name)|trans }}"
        "{{ 'known'|trans(domain=section) }}",
    )

    assert _extracted(template) == {"_undefined": {"known": "known"}}


def test_other_filters_and_calls_are_no_message(tmp_path: Path) -> None:
    template = _write(tmp_path / "page.html.j2", "{{ 'a'|upper }}{{ range(3)|list }}{{ x() }}")

    assert _extracted(template) == {}


def test_found_messages_are_translated_as_the_prefix_and_their_id(tmp_path: Path) -> None:
    template = _write(tmp_path / "page.html.j2", "{{ 'hello'|trans }}")

    assert _extracted(template, "__") == {"messages": {"hello": "__hello"}}


def test_a_broken_template_is_skipped(tmp_path: Path) -> None:
    broken = _write(tmp_path / "broken.html.j2", "{% if %}{{ 'lost'|trans }}")
    kept = _write(tmp_path / "kept.html.j2", "{{ 'kept'|trans }}")

    assert _extracted([broken, kept]) == {"messages": {"kept": "kept"}}


def test_a_directory_is_searched_for_templates_but_hidden_ones(tmp_path: Path) -> None:
    _ = _write(tmp_path / "pages" / "a.html.j2", "{{ 'a'|trans }}")
    _ = _write(tmp_path / "mail" / "b.txt.jinja", "{{ 'b'|trans }}")
    _ = _write(tmp_path / "code.py", "{{ 'not a template'|trans }}")
    _ = _write(tmp_path / ".cache" / "c.html.j2", "{{ 'hidden'|trans }}")

    assert _extracted(tmp_path) == {"messages": {"a": "a", "b": "b"}}


def test_a_file_named_but_not_a_template_is_left_out(tmp_path: Path) -> None:
    code = _write(tmp_path / "code.py", "{{ 'not a template'|trans }}")

    assert _extracted([code]) == {}


def test_a_template_named_that_does_not_exist_is_refused(tmp_path: Path) -> None:
    with pytest.raises(InvalidArgumentError, match="does not exist"):
        _ = _extracted([tmp_path / "missing.html.j2"])


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions")
def test_a_directory_that_cannot_be_listed_stops_the_extraction(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    locked.mkdir()
    locked.chmod(0)

    try:
        with pytest.raises(PermissionError):
            _ = _extracted(tmp_path)
    finally:
        locked.chmod(0o700)


def test_the_prefix_can_be_set_later(tmp_path: Path) -> None:
    template = _write(tmp_path / "page.html.j2", "{{ 'hello'|trans }}")
    extractor = _extractor()
    catalogue = MessageCatalogue("en")

    extractor.set_prefix("new_")
    extractor.extract(template, catalogue)

    assert catalogue.all() == {"messages": {"hello": "new_hello"}}
