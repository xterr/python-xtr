from __future__ import annotations

import json
from collections.abc import Mapping

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder


def test_media_features_are_sent_as_one_json_object() -> None:
    builder = chromium_builder().emulated_media_features(
        {"prefers-color-scheme": "dark", "prefers-reduced-motion": "reduce"}
    )

    assert json.loads(str(builder.build_payload().body["emulatedMediaFeatures"])) == {
        "prefers-color-scheme": "dark",
        "prefers-reduced-motion": "reduce",
    }


def test_media_features_given_again_take_the_place_of_those_given_before() -> None:
    builder = (
        chromium_builder()
        .emulated_media_features({"prefers-color-scheme": "dark"})
        .emulated_media_features({"prefers-reduced-motion": "reduce"})
    )

    assert builder.build_payload().body == {
        "emulatedMediaFeatures": '{"prefers-reduced-motion":"reduce"}'
    }


def test_no_media_feature_given_sends_none() -> None:
    builder = (
        chromium_builder()
        .emulated_media_features({"prefers-color-scheme": "dark"})
        .emulated_media_features({})
    )

    assert builder.build_payload().body == {}


def test_media_features_are_an_option_an_application_may_configure() -> None:
    node = ChromiumBuilder.configuration_nodes()["emulated_media_features"]

    assert (node.value_type, node.variadic) == (Mapping[str, str], False)


def test_media_features_hand_back_the_builder() -> None:
    builder = chromium_builder()

    assert builder.emulated_media_features({"prefers-color-scheme": "dark"}) is builder
