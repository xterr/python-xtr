from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_csp import DirectiveSet, InvalidDirectiveError, Policy

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

NONCES: Mapping[str, Sequence[str]] = {
    "script-src": ["'nonce-s1'"],
    "style-src": ["'nonce-t1'"],
}
MERGE_IDS = ["own-directives", "default-src", "already-inline", "elem-and-nonce", "unrelated"]


def test_it_holds_the_directives_it_is_built_with() -> None:
    directives = DirectiveSet({"default-src": ("'self'",)})

    assert Policy(directives).directives is directives


def test_from_mapping_quotes_the_keywords_and_signatures() -> None:
    policy = Policy.from_mapping(
        {"default-src": ["self"], "script-src": ["self", "https://cdn.example", "sha256-x="]}
    )

    assert policy.directives.build_header_value({}) == (
        "default-src 'self'; script-src 'self' https://cdn.example 'sha256-x='"
    )


def test_from_mapping_passes_flags_and_group_names_through() -> None:
    policy = Policy.from_mapping(
        {"upgrade-insecure-requests": True, "block-all-mixed-content": False, "report-to": "csp"}
    )

    assert policy.directives.build_header_value({}) == "upgrade-insecure-requests; report-to csp"


def test_from_mapping_keeps_an_empty_token_list() -> None:
    policy = Policy.from_mapping({"sandbox": []})

    assert policy.directives.build_header_value({}) == "sandbox"


def test_from_mapping_refuses_an_unknown_directive() -> None:
    with pytest.raises(InvalidDirectiveError):
        _ = Policy.from_mapping({"scritp-src": ["self"]})


def test_from_mapping_refuses_a_single_string_for_a_list() -> None:
    with pytest.raises(InvalidDirectiveError, match="list"):
        _ = Policy.from_mapping({"script-src": "self"})


def test_a_nonce_joins_a_directive_equal_to_default_src() -> None:
    policy = Policy.from_mapping({"default-src": ["self"], "script-src": ["self"]})

    header = policy.directives.build_header_value({"script-src": ["'nonce-abc'"]})

    assert header == "default-src 'self'; script-src 'self' 'nonce-abc'"


@pytest.mark.parametrize(
    ("header_value", "expected"),
    [
        (
            "script-src 'self'; style-src 'self'",
            (
                "script-src 'self' 'unsafe-inline' 'nonce-s1'; "
                "style-src 'self' 'unsafe-inline' 'nonce-t1'"
            ),
        ),
        (
            "default-src 'self'",
            (
                "default-src 'self'; script-src 'self' 'unsafe-inline' 'nonce-s1'; "
                "style-src 'self' 'unsafe-inline' 'nonce-t1'"
            ),
        ),
        (
            "script-src 'unsafe-inline'; style-src 'none'",
            "script-src 'unsafe-inline'; style-src 'unsafe-inline' 'nonce-t1'",
        ),
        (
            "script-src 'unsafe-inline' 'nonce-x'; script-src-elem 'self'",
            (
                "script-src 'unsafe-inline' 'nonce-x' 'unsafe-inline' 'nonce-s1'; "
                "script-src-elem 'self' 'unsafe-inline' 'nonce-s1'"
            ),
        ),
        ("img-src *", "img-src *"),
    ],
    ids=MERGE_IDS,
)
def test_merging_with_unsafe_inline_adds_it_before_the_signatures(
    header_value: str, expected: str
) -> None:
    assert Policy.merge_into(header_value, NONCES, add_unsafe_inline=True) == expected


@pytest.mark.parametrize(
    ("header_value", "expected"),
    [
        (
            "script-src 'self'; style-src 'self'",
            "script-src 'self' 'nonce-s1'; style-src 'self' 'nonce-t1'",
        ),
        (
            "default-src 'self'",
            "default-src 'self'; script-src 'self' 'nonce-s1'; style-src 'self' 'nonce-t1'",
        ),
        (
            "script-src 'unsafe-inline'; style-src 'none'",
            "script-src 'unsafe-inline'; style-src 'nonce-t1'",
        ),
        (
            "script-src 'unsafe-inline' 'nonce-x'; script-src-elem 'self'",
            "script-src 'unsafe-inline' 'nonce-x' 'nonce-s1'; script-src-elem 'self' 'nonce-s1'",
        ),
        ("img-src *", "img-src *"),
    ],
    ids=MERGE_IDS,
)
def test_merging_without_unsafe_inline_adds_only_the_signatures(
    header_value: str, expected: str
) -> None:
    assert Policy.merge_into(header_value, NONCES, add_unsafe_inline=False) == expected


def test_merging_lets_the_signatures_through_a_none_directive_unlike_building_one() -> None:
    merged = Policy.merge_into("default-src 'none'", NONCES, add_unsafe_inline=False)

    assert merged == "default-src 'none'; script-src 'nonce-s1'; style-src 'nonce-t1'"
    assert DirectiveSet({"default-src": ("'none'",)}).build_header_value(NONCES) == (
        "default-src 'none'"
    )


def test_merging_skips_an_absent_elem_directive() -> None:
    merged = Policy.merge_into(
        "default-src 'self'; script-src 'self'", NONCES, add_unsafe_inline=False
    )

    assert "script-src-elem" not in merged


def test_merging_leaves_a_directive_with_no_signatures_alone() -> None:
    merged = Policy.merge_into(
        "script-src 'self'; style-src 'self'",
        {"script-src": ["'nonce-s1'"]},
        add_unsafe_inline=False,
    )

    assert merged == "script-src 'self' 'nonce-s1'; style-src 'self'"


def test_merging_appends_every_signature_in_order() -> None:
    merged = Policy.merge_into(
        "script-src 'self'", {"script-src": ["'nonce-s1'", "'sha256-x='"]}, add_unsafe_inline=False
    )

    assert merged == "script-src 'self' 'nonce-s1' 'sha256-x='"


def test_merging_a_nonce_the_directive_already_carries_does_not_repeat_it() -> None:
    merged = Policy.merge_into(
        "script-src 'self' 'nonce-s1'; style-src 'self' 'nonce-t1'",
        NONCES,
        add_unsafe_inline=True,
    )

    assert merged == (
        "script-src 'self' 'nonce-s1' 'unsafe-inline'; style-src 'self' 'nonce-t1' 'unsafe-inline'"
    )


def test_merging_adds_only_the_signatures_the_directive_lacks() -> None:
    merged = Policy.merge_into(
        "script-src 'self' 'sha256-x='",
        {"script-src": ["'nonce-s1'", "'sha256-x='"]},
        add_unsafe_inline=False,
    )

    assert merged == "script-src 'self' 'sha256-x=' 'nonce-s1'"


def test_building_a_directive_that_already_holds_the_signature_does_not_repeat_it() -> None:
    directives = DirectiveSet({"script-src": ("'self'", "'nonce-s1'")})

    assert directives.build_header_value(NONCES) == "script-src 'self' 'nonce-s1'"


def test_merging_reads_directive_names_in_any_case() -> None:
    merged = Policy.merge_into("Script-Src 'self'", NONCES, add_unsafe_inline=False)

    assert merged == "script-src 'self' 'nonce-s1'"


def test_merging_drops_empty_directives_and_extra_whitespace() -> None:
    merged = Policy.merge_into("  img-src   *  ;; ", NONCES, add_unsafe_inline=False)

    assert merged == "img-src *"
