"""The builder of a route running one PDF operation alone: the options are its stage's.

Gotenberg runs each operation an item of ``stages`` names on a route of its own too,
``/forms/pdf/<operation>``, which reads the stage's options as flat form fields: text, numbers
and booleans as they are, lists and objects as JSON text. A builder of such a route takes the
stage class as the one description of its options — their names, the field each is sent under,
what the operation needs and refuses — so the builder and the stage cannot drift apart.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from types import MappingProxyType
from typing import TYPE_CHECKING, ClassVar, Final, Protocol, Self, cast, override, runtime_checkable

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import (
    ArchivesBehavior,
    DownloadFromBehavior,
    FilesBehavior,
    WebhookBehavior,
)
from xtr_gotenberg.decorator import normalize_payload
from xtr_gotenberg.exception import LogicError, MissingRequiredFieldError
from xtr_gotenberg.stage._file_reference import file_reference

if TYPE_CHECKING:
    from collections.abc import Iterator

    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.builder._registry import Normalizer
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.stage import StageInterface
    from xtr_gotenberg.value_object import JsonValue
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["StageOptionsBuilder", "stage_option_fields"]

_FILES: Final = "files"
_PDF: Final = frozenset({".pdf"})


def stage_option_fields(stage: type[StageInterface]) -> Mapping[str, str]:
    """Return the options of ``stage``, each attribute mapped to the form field Gotenberg reads.

    The field is the attribute in camel case — ``drop_signatures`` is read from
    ``dropSignatures`` — which is how Gotenberg names every stage option.

    Args:
        stage: A stage class, a dataclass whose fields are the options of its operation.

    Raises:
        LogicError: When ``stage`` is not a dataclass.
    """
    return MappingProxyType({option.name: _camel_case(option.name) for option in _fields(stage)})


class StageOptionsBuilder(
    FilesBehavior, ArchivesBehavior, DownloadFromBehavior, WebhookBehavior, AbstractFileBuilder
):
    """A builder of the route running one PDF operation alone on the PDFs it is given.

    A subclass names the stage class of its operation, and declares one setter per option of
    that stage, named after the option's attribute, handing the value to
    :meth:`_set_stage_option`::

        @final
        class RotatePdfBuilder(StageOptionsBuilder, stage=RotateStage):
            @configuration_node
            def angle(self, angle: int) -> Self:
                return self._set_stage_option("angle", angle)

    The rest follows from the stage: the route, ``forms/pdf/<operation>``; the form field each
    option is sent under, and how its value is written; and what a request needs, checked by
    building the stage before anything is sent, so a request is refused for the very reasons
    the stage gives.

    The PDFs to work on are given with ``files()``, ``archives()`` or ``download_from()``. A
    file an option names — the PDF an insertion takes its pages from — is uploaded with them
    under its own name, never renamed by the order the PDFs are worked on in, and Gotenberg
    leaves it out of the PDFs it works on.
    """

    _stage_class: ClassVar[type[StageInterface]]
    """The stage of the operation the route runs."""

    _stage_option_fields: ClassVar[Mapping[str, str]]
    """Each option of the stage, by attribute, mapped to the form field it is sent under."""

    _required_stage_options: ClassVar[tuple[str, ...]]
    """The options the stage cannot be built without, by attribute."""

    _normalize_stage_options: ClassVar[Normalizer | None] = None
    """Writes each option's form field: made for each subclass, as it names its fields."""

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with nothing to send.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to.
            webhook_configuration_registry: The webhooks the application configured, by name.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        super().__init__(client, version_fetcher, logger)
        self._webhook_configurations: WebhookConfigurationRegistryInterface = (
            webhook_configuration_registry
        )

    def __init_subclass__(cls, *, stage: type[StageInterface]) -> None:
        """Take ``stage`` as the description of the subclass's options.

        Args:
            stage: The stage class of the operation the subclass's route runs.

        Raises:
            LogicError: When ``stage`` is not a dataclass.
        """
        super().__init_subclass__()
        cls._stage_class = stage
        cls._stage_option_fields = stage_option_fields(stage)
        cls._required_stage_options = tuple(
            option.name for option in _fields(stage) if _is_required(option)
        )
        if cls._stage_option_fields:
            cls._normalize_stage_options = _option_normalizer(*cls._stage_option_fields.values())

    @property
    @override
    def _endpoint(self) -> str:
        """The route running the stage's operation alone: ``forms/pdf/<operation>``."""
        return f"forms/pdf/{self._stage_class.operation.value}"

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        """The route works on PDFs only."""
        return _PDF

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, as the builder was given them."""
        return self._webhook_configurations

    def _set_stage_option(self, option: str, value: object) -> Self:
        """Hold ``value`` for the stage's ``option``, in place of what it held before.

        Args:
            option: The option's attribute on the stage, which the setter calling this is
                named after.
            value: The value, as the stage takes it; ``None`` unsets the option, so Gotenberg
                applies its own default.

        Returns:
            This builder.

        Raises:
            LogicError: When the stage holds no such option.
        """
        field = self._stage_option_fields.get(option)
        if field is None:
            raise LogicError(
                f"{type(self).__name__} sets {option!r}, which the "
                f"{self._stage_class.operation} stage does not hold: name a setter after one "
                f"of {', '.join(self._stage_option_fields)}"
            )
        if value is None:
            self.get_body_bag().unset(field)
        else:
            self.get_body_bag().set(field, value)
        return self

    def _stage(self) -> StageInterface:
        """Return the stage the options set describe: what the route runs on each PDF.

        Raises:
            MissingRequiredFieldError: When an option the stage cannot do without is not set,
                or the stage says one is missing.
            InvalidBuilderConfigurationError: When the stage refuses an option's value.
        """
        bag = self.get_body_bag()
        options = {
            option: value
            for option, field in self._stage_option_fields.items()
            if (value := bag.get(field)) is not None
        }
        missing = [option for option in self._required_stage_options if option not in options]
        if missing:
            calls = ", ".join(f"{option}()" for option in missing)
            raise MissingRequiredFieldError(
                f"The {self._endpoint} route needs {calls}: set "
                f"{'it' if len(missing) == 1 else 'each'} before asking for the document"
            )
        return self._stage_class(**options)

    @override
    def _validate(self) -> None:
        """Refuse a request with no PDF to work on, or whose options the stage refuses.

        Raises:
            MissingRequiredFieldError: When no PDF is given, or an option the stage needs is
                not set.
            InvalidBuilderConfigurationError: When the stage refuses an option's value.
        """
        self._require_files()
        _ = self._stage()


@runtime_checkable
class _JsonWritable(Protocol):
    """A value object, sent as the JSON it turns into."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the JSON the value object is sent as."""
        ...


def _fields(stage: type[StageInterface]) -> tuple[dataclasses.Field[object], ...]:
    """Return the fields of ``stage``, which are the options of its operation.

    Raises:
        LogicError: When ``stage`` is not a dataclass.
    """
    if not dataclasses.is_dataclass(stage):
        raise LogicError(
            f"{stage.__name__} is not a dataclass, so its options cannot be read from it: a "
            "stage holds each option of its operation as a dataclass field"
        )
    return dataclasses.fields(stage)


def _is_required(option: dataclasses.Field[object]) -> bool:
    """Tell whether the stage cannot be built without ``option``."""
    return option.default is dataclasses.MISSING and option.default_factory is dataclasses.MISSING


def _camel_case(attribute: str) -> str:
    """Return ``attribute`` in camel case: ``source_pages`` as ``sourcePages``."""
    first, *others = attribute.split("_")
    return first + "".join(other[:1].upper() + other[1:] for other in others)


def _option_normalizer(first: str, *others: str) -> Normalizer:
    """Return the normalizer of the option fields of one builder class.

    A function of its own for each class: the fields it normalizes are recorded on it, and the
    fields of one class must not end up on another.
    """

    @normalize_payload(first, *others)
    def normalize(
        _builder: StageOptionsBuilder, field: str, value: object
    ) -> Iterator[tuple[str, object]]:
        return _option_parts(field, value)

    return normalize


def _option_parts(field: str, value: object) -> Iterator[tuple[str, object]]:
    """Send an option's value under its field, and the file it names, if any, under ``files``.

    A file is named by the name Gotenberg keys its upload by, which is how the stage names it.

    Raises:
        LogicError: When the value has no JSON form, which no setter of a stage option holds.
    """
    match value:
        case MultipartFile():
            yield field, file_reference(value)
            yield _FILES, value
        case _:
            yield field, _json_value(field, value)


def _json_value(field: str, value: object) -> JsonValue:
    """Return ``value`` as the JSON value its stage writes it as.

    Raises:
        LogicError: When the value has no JSON form.
    """
    match value:
        # An enumeration member is text or a number itself, and is written as its value.
        case bool() | int() | float() | str():
            return value
        case _JsonWritable():
            return value.to_json()
        case Mapping():
            # Narrowed to a mapping of what nobody typed; each item is written in turn.
            items = cast("Mapping[object, object]", value).items()
            return {str(key): _json_value(field, item) for key, item in items}
        case tuple() | list():
            # Narrowed to a sequence of what nobody typed; each item is written in turn.
            return [_json_value(field, item) for item in cast("Sequence[object]", value)]
        case _:
            raise LogicError(
                f"The option sent as {field!r} holds a {type(value).__name__}, which has no "
                "JSON form: a stage option holds text, a number, a boolean, an enumeration "
                "member, a value object, a file, or a list or mapping of these"
            )
