from __future__ import annotations

from xtr_jinja.decorator import JinjaCallableMarker, as_jinja_test


def test_a_bare_decoration_returns_the_method_unchanged() -> None:
    class Service:
        def odd(self, value: int) -> bool:
            return value % 2 == 1

    original = Service.odd

    assert as_jinja_test(original) is original


def test_a_bare_decoration_declares_a_test_with_the_default_options() -> None:
    class Service:
        @as_jinja_test
        def odd(self, value: int) -> bool:
            return value % 2 == 1

    assert JinjaCallableMarker.attached_to(Service.odd) == (JinjaCallableMarker(kind="test"),)


def test_empty_parentheses_declare_the_same_test_as_a_bare_decoration() -> None:
    class Service:
        @as_jinja_test()
        def odd(self, value: int) -> bool:
            return value % 2 == 1

    assert JinjaCallableMarker.attached_to(Service.odd) == (JinjaCallableMarker(kind="test"),)


def test_a_called_decoration_records_every_option() -> None:
    class Service:
        @as_jinja_test(name="uneven", needs_context=True)
        def odd(self, _context: object, value: int) -> bool:
            return value % 2 == 1

    assert JinjaCallableMarker.attached_to(Service.odd) == (
        JinjaCallableMarker(kind="test", name="uneven", needs_context=True),
    )


def test_the_environment_option_is_recorded() -> None:
    class Service:
        @as_jinja_test(needs_environment=True)
        def odd(self, _environment: object, value: int) -> bool:
            return value % 2 == 1

    assert JinjaCallableMarker.attached_to(Service.odd) == (
        JinjaCallableMarker(kind="test", needs_environment=True),
    )
