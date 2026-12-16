"""The stage filling the form fields of each PDF."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, assert_never, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import MissingRequiredFieldError

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["SetFormStage"]


@final
@dataclass(frozen=True, slots=True)
class SetFormStage:
    """Fill form fields of each PDF, keyed by their fully qualified names."""

    operation: ClassVar[StageOperation] = StageOperation.SET_FORM

    fields: Mapping[str, str | tuple[str, ...]]
    """Each field's value: text, a check box's state such as ``"Yes"`` or ``"Off"``, or the
    choices of a list that selects several."""

    def __post_init__(self) -> None:
        """Refuse a form filling nothing, which Gotenberg answers with a 400.

        Raises:
            MissingRequiredFieldError: When ``fields`` is empty.
        """
        if not self.fields:
            raise MissingRequiredFieldError(
                "The set-form stage needs fields: at least one field name mapped to its value"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` filling the fields."""
        return stage_json(
            self.operation, {"fields": {name: _value(value) for name, value in self.fields.items()}}
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the values travel in the stage itself."""
        return ()


def _value(value: str | tuple[str, ...]) -> JsonValue:
    match value:
        case str():
            return value
        case tuple():
            return [*value]
        case _:  # pragma: no cover -- exhaustive over the value types
            assert_never(value)
