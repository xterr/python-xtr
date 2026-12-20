from __future__ import annotations

from typing import Literal

import pytest

from xtr_csp import InvalidInlineContentError, ShaComputer

ALERT_SHA256 = "sha256-bhHHL3z2vDgxUt0W3dWQOrprscmda2Y5pLsLg4GF+pI="


@pytest.mark.parametrize(
    ("algorithm", "expected"),
    [
        ("sha256", ALERT_SHA256),
        ("sha384", "sha384-HT2E9NfWiuQ/w1PRai+hTyqW16NIoCGA/m8VQDUopfAtcz6YQjtsMmQd5uRbVDpW"),
        (
            "sha512",
            (
                "sha512-+uuYUxxe7oWIShQrWEmMn/fixz/rxDP4qcAZddXLDM3nN8/tpk1ZC2jXQk6N+mXE65jwfzNVUJL/"
                "qjA3y9KbuQ=="
            ),
        ),
    ],
)
def test_content_is_hashed_with_the_algorithm_it_is_built_with(
    algorithm: Literal["sha256", "sha384", "sha512"], expected: str
) -> None:
    assert ShaComputer(algorithm).compute("alert(1)") == expected


def test_the_inner_text_of_a_script_element_is_hashed() -> None:
    assert ShaComputer("sha256").compute_for_tag("<script>alert(1)</script>", "script") == (
        ALERT_SHA256
    )


def test_the_inner_text_of_a_style_element_is_hashed() -> None:
    signature = ShaComputer("sha256").compute_for_tag("<style>body{color:red}</style>", "style")

    assert signature == "sha256-FcQqt3aNlV7AZnGV4zkQRVeCeJOxbMPnQSx258L803E="


def test_the_inner_text_is_hashed_exactly_as_written() -> None:
    signature = ShaComputer("sha256").compute_for_tag("<script>\nalert(1)\n</script>", "script")

    assert signature == "sha256-J8+4/wmqNoqVGih0Xof49bzVEIwR8aHhR5HvZK1wlzY="


def test_attributes_and_surrounding_whitespace_are_allowed() -> None:
    html = '\n  <script type="module" data-x="1">alert(1)</script>\n'

    assert ShaComputer("sha256").compute_for_tag(html, "script") == ALERT_SHA256


def test_the_tag_is_matched_in_any_case() -> None:
    assert ShaComputer("sha256").compute_for_tag("<SCRIPT>alert(1)</Script>", "script") == (
        ALERT_SHA256
    )


@pytest.mark.parametrize(
    ("html", "tag"),
    [
        ("<p>x</p>", "script"),
        ("alert(1)", "script"),
        ("<style>a{}</style>", "script"),
        ("<script>alert(1)</script>", "style"),
        ("<scripts>alert(1)</scripts>", "script"),
    ],
)
def test_content_without_the_element_is_refused(html: str, tag: Literal["script", "style"]) -> None:
    with pytest.raises(InvalidInlineContentError, match="exactly one") as caught:
        _ = ShaComputer("sha256").compute_for_tag(html, tag)

    assert caught.value.tag == tag


def test_content_with_two_elements_is_refused() -> None:
    with pytest.raises(InvalidInlineContentError, match="exactly one"):
        _ = ShaComputer("sha256").compute_for_tag(
            "<script>a()</script><script>b()</script>", "script"
        )


@pytest.mark.parametrize(
    "html",
    [
        "x<script>alert(1)</script>",
        "<script>alert(1)</script><p>x</p>",
        "<script>alert(1)",
    ],
)
def test_content_beside_the_element_is_refused(html: str) -> None:
    with pytest.raises(InvalidInlineContentError, match="nothing else"):
        _ = ShaComputer("sha256").compute_for_tag(html, "script")
