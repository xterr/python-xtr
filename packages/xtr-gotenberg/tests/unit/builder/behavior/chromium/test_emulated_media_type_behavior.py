from __future__ import annotations

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.enumeration import EmulatedMediaType


def test_the_media_type_is_sent_as_its_value() -> None:
    builder = chromium_builder().emulated_media_type(EmulatedMediaType.SCREEN)

    assert builder.build_payload().body == {"emulatedMediaType": "screen"}


def test_a_media_type_given_again_takes_the_place_of_the_one_before() -> None:
    builder = (
        chromium_builder()
        .emulated_media_type(EmulatedMediaType.SCREEN)
        .emulated_media_type(EmulatedMediaType.PRINT)
    )

    assert builder.build_payload().body == {"emulatedMediaType": "print"}


def test_the_media_type_is_an_option_an_application_may_configure() -> None:
    node = ChromiumBuilder.configuration_nodes()["emulated_media_type"]

    assert (node.value_type, node.variadic) == (EmulatedMediaType, False)


def test_the_media_type_hands_back_the_builder() -> None:
    builder = chromium_builder()

    assert builder.emulated_media_type(EmulatedMediaType.PRINT) is builder
