"""The ``serialize`` and ``normalize`` filters, over the application serializer."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_serializer import (
    NormalizerInterface,  # noqa: TC002 — read when the container evaluates the annotations
    SerializerInterface,  # noqa: TC002 — read when the container evaluates the annotations
)

from .abstract_extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_serializer import NormalizedValue

__all__ = ["SerializerExtension"]


@final
class SerializerExtension(AbstractExtension):
    """Writes values as text, or as plain data, in templates.

    ``{{ book|serialize }}`` writes ``book`` as JSON, ``{{ book|serialize('json', context) }}``
    with options for the call; ``book|normalize`` is its plain data — dictionaries, lists and
    scalars — for the template to read. What is written is escaped like any other value.
    """

    __slots__ = ("_normalizer", "_serializer")

    def __init__(self, serializer: SerializerInterface, normalizer: NormalizerInterface) -> None:
        """Serialize through ``serializer`` and normalize through ``normalizer``."""
        self._serializer = serializer
        self._normalizer = normalizer

    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return {"serialize": self.serialize, "normalize": self.normalize}

    def serialize(
        self,
        data: object,
        format: str = "json",  # noqa: A002 — the name every serializer call uses.
        context: Mapping[str, object] | None = None,
    ) -> str:
        """Return ``data`` written as text in ``format``, with ``context``'s options."""
        return self._serializer.serialize(data, format, context)

    def normalize(
        self,
        data: object,
        format: str | None = None,  # noqa: A002 — the name every serializer call uses.
        context: Mapping[str, object] | None = None,
    ) -> NormalizedValue:
        """Return ``data`` as plain data, for ``format`` when one is in view."""
        return self._normalizer.normalize(data, format, context)
