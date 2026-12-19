from __future__ import annotations

from tests.support.response_events import response_event
from xtr_csp.event_listener import PermissionsPolicyListener


def _sent(policies: dict[str, tuple[str, ...]]) -> str:
    event = response_event()

    PermissionsPolicyListener(policies).on_response(event)

    return event.headers["permissions-policy"]


def test_a_feature_allowed_nowhere_gets_an_empty_list() -> None:
    assert _sent({"camera": ()}) == "camera=()"


def test_self_and_src_are_written_as_tokens() -> None:
    assert _sent({"microphone": ("self", "src")}) == "microphone=(self src)"


def test_an_origin_is_written_quoted() -> None:
    assert _sent({"geolocation": ("self", "https://maps.example.com")}) == (
        'geolocation=(self "https://maps.example.com")'
    )


def test_a_feature_allowed_everywhere_is_written_bare() -> None:
    assert _sent({"fullscreen": ("*",)}) == "fullscreen=*"


def test_features_are_written_in_the_order_given() -> None:
    assert _sent({"camera": (), "microphone": ("self",)}) == "camera=(), microphone=(self)"


def test_a_policy_the_response_already_carries_is_kept() -> None:
    event = response_event(headers={"Permissions-Policy": "camera=*"})

    PermissionsPolicyListener({"camera": ()}).on_response(event)

    assert event.headers.getlist("permissions-policy") == ["camera=*"]
