"""An extension class, and a service declaring a filter on one of its methods."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import as_service

from xtr_jinja import AbstractExtension, as_jinja_filter

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping


@final
@as_service
class Shouting(AbstractExtension):
    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"shout": str.upper}


@final
class Formatting:
    @as_jinja_filter(name="reverse")
    def reverse(self, value: str) -> str:
        return value[::-1]
