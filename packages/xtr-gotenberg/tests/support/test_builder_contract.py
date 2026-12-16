"""The builder-contract harness, on builders of its own: what it lets through, what it catches."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Self, final, override

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import behavior_builder
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder import AbstractFileBuilder, FilesBehavior, Payload
from xtr_gotenberg.decorator import configuration_node, normalize_headers, normalize_payload
from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import RotateStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

    from tests.support.behavior_builder import BehaviorBuilder

pytestmark = pytest.mark.anyio

_PDF = MultipartFile(b"%PDF", "a.pdf")


class _StampText(FilesBehavior, AbstractFileBuilder):
    """Sends to ``forms/pdf/stamp-text``: text, numbers and an enumeration, one of them required."""

    @configuration_node
    def text(self, text: str) -> Self:
        self.get_body_bag().set("text", text)
        return self

    @configuration_node
    def font_size(self, size: float) -> Self:
        self.get_body_bag().set("fontSize", size)
        return self

    @configuration_node
    def position(self, position: StampPosition) -> Self:
        self.get_body_bag().set("position", position)
        return self

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/pdf/stamp-text"

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        return frozenset({".pdf"})

    @override
    def _validate(self) -> None:
        self._require_files()
        if self.get_body_bag().get("text") is None:
            raise MissingRequiredFieldError("The stamp-text route needs a text")


class _Split(FilesBehavior, AbstractFileBuilder):
    """Sends to ``forms/pdf/split``: an integer, a JSON array and a boolean."""

    @configuration_node
    def every(self, every: int) -> Self:
        self.get_body_bag().set("every", every)
        return self

    @configuration_node
    def ranges(self, *ranges: str) -> Self:
        self.get_body_bag().set("ranges", ranges)
        return self

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        self.get_body_bag().set("dropSignatures", drop)
        return self

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/pdf/split"

    @property
    @override
    def _allowed_file_extensions(self) -> frozenset[str]:
        return frozenset({".pdf"})

    @override
    def _validate(self) -> None:
        self._require_files()


def _made[BuilderT: AbstractFileBuilder](builder_class: type[BuilderT]) -> Callable[[], BuilderT]:
    def make() -> BuilderT:
        return builder_class(
            RecordingClient(), CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED))
        )

    return make


_PIPE: Final = BuilderContract(
    "/forms/pdf/pipe",
    behavior_builder,
    node_arguments={
        "download_from": (DownloadFrom("https://files.example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_PDF),
        "stages": lambda builder: builder.stages(RotateStage(90)),
    },
)
_STAMP_TEXT: Final = BuilderContract(
    "/forms/pdf/stamp-text",
    _made(_StampText),
    required_field_setters={
        "files": lambda builder: builder.files(_PDF),
        "text": lambda builder: builder.text("DRAFT"),
    },
)
_SPLIT: Final = BuilderContract(
    "/forms/pdf/split",
    _made(_Split),
    node_arguments={"ranges": ("1", "2-3")},
    required_field_setters={"files": lambda builder: builder.files(_PDF)},
)


# ---- builders keeping their contract ------------------------------------------------------


async def test_a_builder_made_of_every_shared_behaviour_meets_the_pipe_route() -> None:
    await _PIPE.assert_all()


async def test_a_builder_of_text_numbers_and_an_enumeration_meets_its_route() -> None:
    await _STAMP_TEXT.assert_all()


async def test_a_builder_of_an_integer_a_json_array_and_a_boolean_meets_its_route() -> None:
    await _SPLIT.assert_all()


# ---- the route --------------------------------------------------------------------------


def test_a_builder_sending_elsewhere_than_its_route_is_caught() -> None:
    with pytest.raises(AssertionError, match="forms/pdf/split"):
        BuilderContract("/forms/pdf/stamp-text", _made(_Split)).assert_endpoint()


# ---- names the builder declares ---------------------------------------------------------


@final
class _NormalizesAnUnknownField(_Split):
    @normalize_payload("pageRanges")
    def _normalize_page_ranges(self, field: str, value: object) -> Iterator[tuple[str, object]]:
        yield field, value


@final
class _NormalizesAnUnknownHeader(_Split):
    @normalize_headers("Gotenberg-Webhook-Error-Url")
    def _normalize_error_url(self, name: str, value: object) -> Iterator[tuple[str, object]]:
        yield name, value


def test_a_normalizer_of_a_field_the_route_does_not_read_is_caught() -> None:
    with pytest.raises(AssertionError, match="pageRanges"):
        BuilderContract("/forms/pdf/split", _made(_NormalizesAnUnknownField)).assert_normalizers()


def test_a_normalizer_of_a_header_the_route_does_not_read_is_caught() -> None:
    contract = BuilderContract("/forms/pdf/split", _made(_NormalizesAnUnknownHeader))

    with pytest.raises(AssertionError, match="Gotenberg-Webhook-Error-Url"):
        contract.assert_normalizers()


# ---- configuration nodes ----------------------------------------------------------------


@final
class _MisnamesAField(_Split):
    @configuration_node
    @override
    def drop_signatures(self, drop: bool = True) -> Self:
        self.get_body_bag().set("dropSignature", drop)
        return self


@final
class _SendsRangesAsText(_Split):
    @configuration_node
    @override
    def ranges(self, *ranges: str) -> Self:
        self.get_body_bag().set("ranges", ",".join(ranges))
        return self


@final
class _NeedsAnArgument(_Split):
    @configuration_node
    def cover(self, cover: MultipartFile) -> Self:
        self.get_body_bag().set("files", (cover,))
        return self


@final
class _RefusesTheSample(_StampText):
    @configuration_node
    @override
    def text(self, text: str) -> Self:
        if text != "DRAFT":
            raise InvalidBuilderConfigurationError("only DRAFT")
        return super().text(text)


async def test_a_setter_writing_a_field_the_route_does_not_read_is_caught() -> None:
    contract = BuilderContract("/forms/pdf/split", _made(_MisnamesAField), {"ranges": ("1",)})

    with pytest.raises(AssertionError, match=r"drop_signatures.*'dropSignature'"):
        await contract.assert_configuration_nodes()


async def test_a_setter_writing_a_field_the_wrong_way_is_caught() -> None:
    contract = BuilderContract("/forms/pdf/split", _made(_SendsRangesAsText), {"ranges": ("1",)})

    with pytest.raises(AssertionError, match=r"ranges.*JSON"):
        await contract.assert_configuration_nodes()


async def test_a_setter_whose_value_has_no_sample_of_its_own_needs_its_arguments() -> None:
    contract = BuilderContract("/forms/pdf/split", _made(_NeedsAnArgument), {"ranges": ("1",)})

    with pytest.raises(AssertionError, match=r"cover.*node_arguments"):
        await contract.assert_configuration_nodes()


async def test_a_setter_refusing_its_sample_is_caught_naming_what_it_said() -> None:
    contract = BuilderContract("/forms/pdf/stamp-text", _made(_RefusesTheSample))

    with pytest.raises(AssertionError, match=r"text.*only DRAFT"):
        await contract.assert_configuration_nodes()


async def test_a_setter_refusing_its_sample_passes_with_arguments_it_takes() -> None:
    await BuilderContract(
        "/forms/pdf/stamp-text", _made(_RefusesTheSample), {"text": ("DRAFT",)}
    ).assert_configuration_nodes()


async def test_arguments_for_a_node_the_builder_does_not_declare_are_caught() -> None:
    contract = BuilderContract("/forms/pdf/split", _made(_Split), {"ranges": ("1",), "rnages": ()})

    with pytest.raises(AssertionError, match="rnages"):
        await contract.assert_configuration_nodes()


# ---- required fields --------------------------------------------------------------------


@final
class _ChecksNothing(_StampText):
    @override
    def _validate(self) -> None:
        pass


def _stamp_text(
    builder_factory: Callable[[], _StampText],
    required_field_setters: dict[str, Callable[[_StampText], object]],
) -> BuilderContract[_StampText]:
    return BuilderContract(
        "/forms/pdf/stamp-text", builder_factory, required_field_setters=required_field_setters
    )


async def test_a_required_field_the_builder_does_not_check_is_caught() -> None:
    contract = _stamp_text(
        _made(_ChecksNothing),
        {"files": lambda builder: builder.files(_PDF), "text": lambda builder: builder.text("x")},
    )

    with pytest.raises(AssertionError, match=r"'files'.*not refused"):
        await contract.assert_required_fields()


async def test_a_required_field_nothing_says_how_to_set_is_caught() -> None:
    contract = _stamp_text(_made(_StampText), {"files": lambda builder: builder.files(_PDF)})

    with pytest.raises(AssertionError, match=r"'text'.*required_field_setters"):
        await contract.assert_required_fields()


async def test_a_setter_given_for_a_field_the_route_does_not_require_is_caught() -> None:
    contract = _stamp_text(
        _made(_StampText),
        {
            "files": lambda builder: builder.files(_PDF),
            "text": lambda builder: builder.text("x"),
            "fontSize": lambda builder: builder.font_size(12),
        },
    )

    with pytest.raises(AssertionError, match=r"'fontSize'.*does not require"):
        await contract.assert_required_fields()


async def test_a_setter_not_sending_the_field_it_stands_for_is_caught() -> None:
    contract = _stamp_text(
        _made(_ChecksNothing),
        {
            "files": lambda builder: builder.files(_PDF),
            "text": lambda builder: builder.font_size(1),
        },
    )

    with pytest.raises(AssertionError, match=r"'text'.*does not send it"):
        await contract.assert_required_fields()


async def test_a_builder_refusing_the_completed_request_is_caught() -> None:
    contract = _stamp_text(
        _made(_StampText),
        {"files": lambda builder: builder.font_size(1), "text": lambda builder: builder.text("x")},
    )

    with pytest.raises(AssertionError, match="refused"):
        await contract.assert_required_fields()


# ---- payloads -----------------------------------------------------------------------------


def _assert_split(**body: str | tuple[MultipartFile, ...]) -> None:
    _SPLIT.assert_payload(Payload(body, {}))


def test_a_payload_holding_what_the_route_reads_passes() -> None:
    _assert_split(
        files=(_PDF,),
        archives=(MultipartFile(b"PK", "docs.zip"),),
        downloadFrom='[{"url":"https://files.example.com/a.pdf"}]',
        every="2",
        ranges='["1","2-3"]',
        dropSignatures="false",
    )


def test_a_field_sent_the_wrong_way_is_caught_naming_it_and_the_way_it_is_read() -> None:
    with pytest.raises(AssertionError, match=r"'ranges' is not JSON"):
        _assert_split(ranges="1,2-3")


def test_a_field_the_route_does_not_read_is_caught() -> None:
    with pytest.raises(AssertionError, match="'pageRanges'"):
        _assert_split(pageRanges="1-2")


def test_a_header_the_route_does_not_read_is_caught() -> None:
    with pytest.raises(AssertionError, match="'Gotenberg-Webhook-Url'"):
        BuilderContract("/forms/pdf/info", _made(_Split)).assert_payload(
            Payload({}, {"Gotenberg-Webhook-Url": "https://hooks.example.com"})
        )


def test_every_problem_is_reported_at_once() -> None:
    with pytest.raises(AssertionError, match=r"(?s)every.*dropSignatures"):
        _assert_split(every="two", dropSignatures="yes")


def test_a_contract_makes_its_builders_with_the_factory_it_was_given() -> None:
    builder: BehaviorBuilder = _PIPE.builder_factory()

    assert builder.build_payload() == Payload({}, {})
