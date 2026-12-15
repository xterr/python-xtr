from __future__ import annotations

from xtr_jinja.decorator import JinjaCallableMarker, as_jinja_filter


def test_a_bare_decoration_returns_the_method_unchanged() -> None:
    class Service:
        def shout(self, value: str) -> str:
            return value.upper()

    original = Service.shout

    assert as_jinja_filter(original) is original


def test_a_bare_decoration_declares_a_filter_with_the_default_options() -> None:
    class Service:
        @as_jinja_filter
        def shout(self, value: str) -> str:
            return value.upper()

    assert JinjaCallableMarker.attached_to(Service.shout) == (JinjaCallableMarker(kind="filter"),)


def test_empty_parentheses_declare_the_same_filter_as_a_bare_decoration() -> None:
    class Service:
        @as_jinja_filter()
        def shout(self, value: str) -> str:
            return value.upper()

    assert JinjaCallableMarker.attached_to(Service.shout) == (JinjaCallableMarker(kind="filter"),)


def test_a_called_decoration_records_every_option() -> None:
    class Service:
        @as_jinja_filter(name="loud", needs_context=True, is_safe=True)
        def shout(self, _context: object, value: str) -> str:
            return value.upper()

    assert JinjaCallableMarker.attached_to(Service.shout) == (
        JinjaCallableMarker(kind="filter", name="loud", needs_context=True, is_safe=True),
    )


def test_the_environment_option_is_recorded() -> None:
    class Service:
        @as_jinja_filter(needs_environment=True)
        def shout(self, _environment: object, value: str) -> str:
            return value.upper()

    assert JinjaCallableMarker.attached_to(Service.shout) == (
        JinjaCallableMarker(kind="filter", needs_environment=True),
    )


def test_stacked_decorations_declare_one_filter_each() -> None:
    class Service:
        @as_jinja_filter(name="upper")
        @as_jinja_filter(name="shout")
        def shout(self, value: str) -> str:
            return value.upper()

    names = [marker.name for marker in JinjaCallableMarker.attached_to(Service.shout)]

    assert names == ["shout", "upper"]
