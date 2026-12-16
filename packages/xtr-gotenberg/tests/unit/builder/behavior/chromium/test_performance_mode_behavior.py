from __future__ import annotations

from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder


def test_both_events_are_skipped_when_asked_with_no_value() -> None:
    builder = chromium_builder().skip_network_idle_event().skip_network_almost_idle_event()

    assert builder.build_payload().body == {
        "skipNetworkIdleEvent": "true",
        "skipNetworkAlmostIdleEvent": "true",
    }


def test_both_events_are_waited_for_when_asked_not_to_skip_them() -> None:
    builder = (
        chromium_builder()
        .skip_network_idle_event(skip=False)
        .skip_network_almost_idle_event(skip=False)
    )

    assert builder.build_payload().body == {
        "skipNetworkIdleEvent": "false",
        "skipNetworkAlmostIdleEvent": "false",
    }


def test_both_are_options_an_application_may_configure() -> None:
    nodes = ChromiumBuilder.configuration_nodes()

    assert [
        nodes[name].value_type
        for name in ("skip_network_idle_event", "skip_network_almost_idle_event")
    ] == [bool, bool]


def test_both_hand_back_the_builder() -> None:
    builder = chromium_builder()

    assert (builder.skip_network_idle_event(), builder.skip_network_almost_idle_event()) == (
        builder,
        builder,
    )
