from __future__ import annotations

import json

from tests.support.behavior_builder import BehaviorBuilder, behavior_builder
from xtr_gotenberg.value_object import DownloadFrom

_REPORT = DownloadFrom("https://files.example.com/report.pdf")
_ANNEX = DownloadFrom(
    "https://files.example.com/annex",
    extra_http_headers={"Authorization": "Bearer t"},
    filename="annex.pdf",
)


def test_downloads_are_sent_as_one_json_array_in_the_order_given() -> None:
    payload = behavior_builder().download_from(_REPORT, _ANNEX).build_payload()

    assert json.loads(str(payload.body["downloadFrom"])) == [
        {"url": "https://files.example.com/report.pdf", "extraHttpHeaders": {}},
        {
            "url": "https://files.example.com/annex",
            "extraHttpHeaders": {"Authorization": "Bearer t"},
            "filename": "annex.pdf",
        },
    ]


def test_downloads_given_again_take_the_place_of_those_given_before() -> None:
    payload = behavior_builder().download_from(_REPORT).download_from(_ANNEX).build_payload()

    assert payload.body["downloadFrom"] == (
        '[{"url":"https://files.example.com/annex",'
        '"extraHttpHeaders":{"Authorization":"Bearer t"},"filename":"annex.pdf"}]'
    )


def test_no_download_given_leaves_the_field_out() -> None:
    payload = behavior_builder().download_from(_REPORT).download_from().build_payload()

    assert payload.body == {}


def test_downloads_are_an_option_an_application_may_configure() -> None:
    node = BehaviorBuilder.configuration_nodes()["download_from"]

    assert (node.value_type, node.variadic) == (DownloadFrom, True)


def test_download_from_hands_back_the_builder() -> None:
    builder = behavior_builder()

    assert builder.download_from(_REPORT) is builder
