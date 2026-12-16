"""A check that a builder sends what its Gotenberg route reads, driven by the pinned field table.

A builder's test suite states the builder's contract once, and checks it whole::

    CONTRACT = BuilderContract(
        "/forms/pdf/merge",
        merge_builder,
        node_arguments={"download_from": (DownloadFrom("https://example.com/a.pdf"),)},
        required_field_setters={"files": lambda builder: builder.files(Path("a.pdf"))},
    )


    async def test_it_meets_its_route() -> None:
        await CONTRACT.assert_all()

or one part at a time with the other ``assert_*`` methods; ``assert_payload`` checks any
payload, such as one built after a setter that is no configuration node.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Final, final

from tests.support.route_table import table_route
from xtr_gotenberg.builder import AbstractBuilder
from xtr_gotenberg.builder._registry import registry_of
from xtr_gotenberg.builder._webhook_delivery import read_named_webhook
from xtr_gotenberg.exception import GotenbergError, MissingRequiredFieldError

if TYPE_CHECKING:
    from tests.support.route_table import Route
    from xtr_gotenberg.builder import ConfigurationNode, Payload

__all__ = ["BuilderContract"]

_SAMPLES: Final[Mapping[object, object]] = {bool: True, int: 2, float: 1.5, str: "sample"}
"""The value a configuration node of each of these types is called with, unless told."""


@final
@dataclass(frozen=True, slots=True)
class BuilderContract[BuilderT: AbstractBuilder[object, object]]:
    """What a builder sends, checked against what its route reads in the pinned field table.

    Attributes:
        route: The route's path in the table, such as ``/forms/pdf/merge``.
        builder_factory: Makes a builder with nothing set.
        node_arguments: The arguments each configuration node's setter is called with. A
            node whose value is a ``bool``, an ``int``, a ``float``, a ``str`` or an
            enumeration has a sample of its own; any other has to be given here.
        required_field_setters: For each field the route requires, what sets it on a
            builder — one entry per required field, and no other.
    """

    route: str
    builder_factory: Callable[[], BuilderT]
    node_arguments: Mapping[str, tuple[object, ...]] = field(
        default_factory=dict[str, tuple[object, ...]]
    )
    required_field_setters: Mapping[str, Callable[[BuilderT], object]] = field(
        default_factory=dict[str, Callable[[BuilderT], object]]
    )

    async def assert_all(self) -> None:
        """Check the route, the normalizers, the configuration nodes and the required fields."""
        self.assert_endpoint()
        self.assert_normalizers()
        await self.assert_configuration_nodes()
        await self.assert_required_fields()

    def assert_endpoint(self) -> None:
        """Check the builder sends to its route."""
        route = table_route(self.route)
        builder = self.builder_factory()
        sent = f"/{builder._endpoint}"
        if sent != route.path:
            raise AssertionError(f"{type(builder).__name__} sends to {sent!r}, not {route.path!r}")

    def assert_normalizers(self) -> None:
        """Check every field and header the builder normalizes is one its route reads."""
        route = table_route(self.route)
        builder_class = type(self.builder_factory())
        registry = registry_of(builder_class)
        self._fail(
            [
                f"{builder_class.__name__} normalizes {name!r}, which {route.path} does not read"
                for names, read in (
                    (registry.payload_normalizers, route.fields),
                    (registry.header_normalizers, route.headers),
                )
                for name in names
                if name not in read
            ]
        )

    async def assert_configuration_nodes(self) -> None:
        """Check each configuration node sends only fields and headers its route reads, as read.

        Each node's setter is called on a builder of its own, with its arguments or its
        sample, and the payload built from it — a webhook it names read first, as when the
        request goes out — is checked by :meth:`assert_payload`.
        """
        builder_class = type(self.builder_factory())
        nodes = builder_class.configuration_nodes()
        problems = [
            f"node_arguments names {name!r}, no configuration node of {builder_class.__name__}"
            for name in self.node_arguments
            if name not in nodes
        ]
        for node in nodes.values():
            problems += await self._node_problems(node)
        self._fail(problems)

    async def assert_required_fields(self) -> None:
        """Check the builder refuses a request missing any field its route requires.

        With every required field set, ``_validate()`` lets the request through and it sends
        each of them; with any one left unset, ``_validate()`` refuses it. ``_prepare()``
        runs first, as when a document is asked for.
        """
        required = table_route(self.route).required
        self._fail(
            [
                f"the route requires {name!r}: say how to set it in required_field_setters"
                for name in required
                if name not in self.required_field_setters
            ]
            + [
                f"required_field_setters names {name!r}, which the route does not require"
                for name in self.required_field_setters
                if name not in required
            ]
        )
        problems = await self._complete_request_problems(required)
        for name in required:
            builder = await self._prepared(leaving_out=name)
            try:
                builder._validate()
            except MissingRequiredFieldError:
                continue
            problems.append(f"{name!r} left unset is not refused by _validate()")
        self._fail(problems)

    def assert_payload(self, payload: Payload) -> None:
        """Check ``payload`` sends only fields and headers the route reads, as it reads them."""
        self._fail(self._payload_problems(payload))

    async def _node_problems(self, node: ConfigurationNode) -> list[str]:
        arguments = self.node_arguments.get(node.name, _sample(node.value_type))
        if arguments is None:
            return [
                (
                    f"{node.name} takes {node.value_type!r}, which has no sample: give its "
                    "arguments in node_arguments"
                )
            ]
        called = f"{node.name}{arguments!r}"
        builder = self.builder_factory()
        try:
            _ = node.setter(builder, *arguments)
            await read_named_webhook(builder.get_headers_bag())
            payload = builder.build_payload()
        except GotenbergError as error:
            return [f"{called} refused: {error}"]
        return [f"{called}: {problem}" for problem in self._payload_problems(payload)]

    async def _complete_request_problems(self, required: tuple[str, ...]) -> list[str]:
        builder = await self._prepared(leaving_out=None)
        try:
            builder._validate()
        except MissingRequiredFieldError as error:
            return [f"_validate() refused the request with every required field set: {error}"]
        payload = builder.build_payload()
        return [
            f"the setter given for {name!r} does not send it"
            for name in required
            if name not in payload.body
        ] + self._payload_problems(payload)

    async def _prepared(self, *, leaving_out: str | None) -> BuilderT:
        builder = self.builder_factory()
        for name, setter in self.required_field_setters.items():
            if name != leaving_out:
                _ = setter(builder)
        await builder._prepare()
        return builder

    def _payload_problems(self, payload: Payload) -> list[str]:
        route: Route = table_route(self.route)
        problems: list[str] = []
        for name, value in payload.body.items():
            read = route.fields.get(name)
            problem = f"is not a field {route.path} reads" if read is None else read.problem(value)
            if problem is not None:
                problems.append(f"{name!r} {problem}")
        problems += [
            f"{name!r} is not a header {route.path} reads"
            for name in payload.headers
            if name not in route.headers
        ]
        return problems

    def _fail(self, problems: list[str]) -> None:
        if problems:
            raise AssertionError(f"{self.route}:\n  " + "\n  ".join(problems))


def _sample(value_type: object) -> tuple[object, ...] | None:
    """Return the arguments a setter taking ``value_type`` is called with, when it has some."""
    if isinstance(value_type, type) and issubclass(value_type, Enum):
        return (next(iter(value_type)),)
    return next(((sample,) for kind, sample in _SAMPLES.items() if kind is value_type), None)
