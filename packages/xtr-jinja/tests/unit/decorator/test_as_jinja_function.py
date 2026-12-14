from __future__ import annotations

from xtr_jinja.decorator import JinjaCallableMarker, as_jinja_function


def test_a_bare_decoration_returns_the_method_unchanged() -> None:
    class Service:
        def greet(self, name: str) -> str:
            return f"Hello {name}"

    original = Service.greet

    assert as_jinja_function(original) is original


def test_a_bare_decoration_declares_a_function_with_the_default_options() -> None:
    class Service:
        @as_jinja_function
        def greet(self, name: str) -> str:
            return f"Hello {name}"

    assert JinjaCallableMarker.attached_to(Service.greet) == (JinjaCallableMarker(kind="function"),)


def test_empty_parentheses_declare_the_same_function_as_a_bare_decoration() -> None:
    class Service:
        @as_jinja_function()
        def greet(self, name: str) -> str:
            return f"Hello {name}"

    assert JinjaCallableMarker.attached_to(Service.greet) == (JinjaCallableMarker(kind="function"),)


def test_a_called_decoration_records_every_option() -> None:
    class Service:
        @as_jinja_function(name="hello", needs_environment=True, is_safe=True)
        def greet(self, _environment: object, name: str) -> str:
            return f"Hello {name}"

    assert JinjaCallableMarker.attached_to(Service.greet) == (
        JinjaCallableMarker(kind="function", name="hello", needs_environment=True, is_safe=True),
    )


def test_the_context_option_is_recorded() -> None:
    class Service:
        @as_jinja_function(needs_context=True)
        def greet(self, _context: object, name: str) -> str:
            return f"Hello {name}"

    assert JinjaCallableMarker.attached_to(Service.greet) == (
        JinjaCallableMarker(kind="function", needs_context=True),
    )
