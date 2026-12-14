from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

import jinja2
import pytest

from xtr_jinja.cache import environment_salt


@dataclass(frozen=True, slots=True)
class _Arguments:
    enable_async: bool = True
    options: Mapping[str, object] = field(
        default_factory=lambda: {"trim_blocks": True, "lstrip_blocks": True}
    )
    autoescape_id: str = "xtr_jinja.FileExtensionEscapingStrategy.guess"
    code_generator: str = "jinja2.compiler.CodeGenerator"
    extensions: tuple[str, ...] = ("jinja2.ext.do", "jinja2.ext.loopcontrols")
    callables: tuple[str, ...] = ("filter:shout:none:sync", "test:odd:context:async")


def _salt(arguments: _Arguments) -> str:
    return environment_salt(
        enable_async=arguments.enable_async,
        options=arguments.options,
        autoescape_id=arguments.autoescape_id,
        code_generator=arguments.code_generator,
        extensions=arguments.extensions,
        callables=arguments.callables,
    )


def test_the_same_arguments_give_the_same_salt() -> None:
    assert _salt(_Arguments()) == _salt(_Arguments())


def test_the_order_options_are_given_in_does_not_change_the_salt() -> None:
    reordered = _Arguments(options={"lstrip_blocks": True, "trim_blocks": True})

    assert _salt(reordered) == _salt(_Arguments())


def test_the_order_extensions_are_given_in_does_not_change_the_salt() -> None:
    reordered = _Arguments(extensions=("jinja2.ext.loopcontrols", "jinja2.ext.do"))

    assert _salt(reordered) == _salt(_Arguments())


def test_the_order_callables_are_given_in_does_not_change_the_salt() -> None:
    reordered = _Arguments(callables=("test:odd:context:async", "filter:shout:none:sync"))

    assert _salt(reordered) == _salt(_Arguments())


@pytest.mark.parametrize(
    "changed",
    [
        pytest.param(_Arguments(enable_async=False), id="enable_async"),
        pytest.param(
            _Arguments(options={"trim_blocks": False, "lstrip_blocks": True}), id="option value"
        ),
        pytest.param(
            _Arguments(
                options={"trim_blocks": True, "lstrip_blocks": True, "keep_trailing_newline": True}
            ),
            id="option added",
        ),
        pytest.param(_Arguments(autoescape_id="builtins.bool"), id="autoescape_id"),
        pytest.param(
            _Arguments(code_generator="tests.ProfilingCodeGenerator"), id="code_generator"
        ),
        pytest.param(_Arguments(extensions=("jinja2.ext.do",)), id="extensions"),
        pytest.param(
            _Arguments(callables=("filter:shout:context:sync", "test:odd:context:async")),
            id="callables",
        ),
    ],
)
def test_every_argument_changes_the_salt(changed: _Arguments) -> None:
    assert _salt(changed) != _salt(_Arguments())


def test_another_engine_version_changes_the_salt(monkeypatch: pytest.MonkeyPatch) -> None:
    before = _salt(_Arguments())
    monkeypatch.setattr(jinja2, "__version__", "0.0.0")

    assert _salt(_Arguments()) != before
