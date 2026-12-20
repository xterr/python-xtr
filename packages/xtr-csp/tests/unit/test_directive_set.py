from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from xtr_csp import DirectiveSet, InvalidDirectiveError

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

NONCES: Mapping[str, Sequence[str]] = {
    "script-src": ["'nonce-abc'"],
    "style-src": ["'nonce-def'"],
}
FALLING_BACK_TO_DEFAULT_SRC = [
    "script-src",
    "style-src",
    "img-src",
    "font-src",
    "connect-src",
    "media-src",
    "object-src",
    "manifest-src",
]
FALLING_BACK_THROUGH_ANOTHER = [
    "script-src-elem",
    "script-src-attr",
    "style-src-elem",
    "style-src-attr",
    "frame-src",
    "child-src",
    "worker-src",
]
SOURCE_LISTS = ["default-src", *FALLING_BACK_TO_DEFAULT_SRC, *FALLING_BACK_THROUGH_ANOTHER]
WITHOUT_FALLBACK = ["base-uri", "form-action", "frame-ancestors"]


def _header(
    directives: Mapping[str, Sequence[str] | bool | str],
    signatures: Mapping[str, Sequence[str]] | None = None,
) -> str:
    return DirectiveSet(directives).build_header_value(signatures or {})


@pytest.mark.parametrize("name", [*SOURCE_LISTS, *WITHOUT_FALLBACK])
def test_a_source_list_is_written_with_its_sources(name: str) -> None:
    assert _header({name: ("'self'", "https://cdn.example")}) == (
        f"{name} 'self' https://cdn.example"
    )


def test_sandbox_with_no_token_is_written_bare() -> None:
    assert _header({"sandbox": ()}) == "sandbox"


def test_sandbox_lists_its_tokens() -> None:
    assert _header({"sandbox": ("allow-scripts", "allow-forms")}) == (
        "sandbox allow-scripts allow-forms"
    )


def test_report_uri_lists_its_uris() -> None:
    assert _header({"report-uri": ("/csp", "https://reports.example")}) == (
        "report-uri /csp https://reports.example"
    )


def test_report_to_names_its_group() -> None:
    assert _header({"report-to": "csp-endpoint"}) == "report-to csp-endpoint"


@pytest.mark.parametrize("name", ["upgrade-insecure-requests", "block-all-mixed-content"])
def test_a_flag_set_to_true_is_written_bare(name: str) -> None:
    assert _header({name: True}) == name


@pytest.mark.parametrize("name", ["upgrade-insecure-requests", "block-all-mixed-content"])
def test_a_flag_set_to_false_is_left_out(name: str) -> None:
    assert _header({name: False, "default-src": ("'self'",)}) == "default-src 'self'"


def test_require_trusted_types_for_lists_its_sink_groups() -> None:
    assert _header({"require-trusted-types-for": ("'script'",)}) == (
        "require-trusted-types-for 'script'"
    )


def test_trusted_types_with_no_policy_is_written_bare() -> None:
    assert _header({"trusted-types": ()}) == "trusted-types"


def test_trusted_types_lists_its_policies() -> None:
    assert _header({"trusted-types": ("default", "'allow-duplicates'")}) == (
        "trusted-types default 'allow-duplicates'"
    )


def test_directives_are_written_in_the_order_given() -> None:
    header = _header(
        {
            "img-src": ("data:",),
            "default-src": ("'self'",),
            "upgrade-insecure-requests": True,
            "report-to": "csp",
        }
    )

    assert header == "img-src data:; default-src 'self'; upgrade-insecure-requests; report-to csp"


def test_no_directive_makes_an_empty_header() -> None:
    assert _header({}) == ""


def test_it_holds_a_directive_it_was_given() -> None:
    assert "script-src" in DirectiveSet({"script-src": ("'self'",)})


def test_it_does_not_hold_a_directive_it_was_not_given() -> None:
    assert "style-src" not in DirectiveSet({"script-src": ("'self'",)})


def test_it_does_not_hold_a_flag_turned_off() -> None:
    assert "upgrade-insecure-requests" not in DirectiveSet({"upgrade-insecure-requests": False})


@pytest.mark.parametrize(
    "directives",
    [
        {"script-src": ("'self'",)},
        {"style-src-elem": ("'self'",)},
        {"default-src": ("'self'",)},
        {"default-src": ("'self'",), "script-src": ("'none'",)},
        {"default-src": ("'none'",), "script-src-elem": ("'self'",)},
        {"script-src": ("'none'",), "style-src": ("'self'",)},
    ],
)
def test_it_accepts_signatures_when_a_script_or_style_directive_would_be_signed(
    directives: Mapping[str, Sequence[str]],
) -> None:
    assert DirectiveSet(directives).accepts_signatures()


@pytest.mark.parametrize(
    "directives",
    [
        {},
        {"img-src": ("'self'",), "script-src-attr": ("'self'",)},
        {"default-src": ("'none'",)},
        {"script-src": ("'none'",), "style-src": ("'none'",)},
        {"default-src": ("'self'",), "script-src": ("'none'",), "style-src": ("'none'",)},
        {"default-src": ("'self'", "'unsafe-inline'")},
        {"script-src": ("'unsafe-inline'",), "style-src-elem": ("'none'",)},
    ],
)
def test_it_accepts_no_signature_when_no_script_or_style_directive_would_be_signed(
    directives: Mapping[str, Sequence[str]],
) -> None:
    assert not DirectiveSet(directives).accepts_signatures()


def test_an_unknown_directive_is_refused() -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = DirectiveSet({"scritp-src": ("'self'",)})

    assert caught.value.directive == "scritp-src"


def test_an_unknown_directive_suggests_the_closest_one() -> None:
    with pytest.raises(InvalidDirectiveError, match='did you mean "script-src"'):
        _ = DirectiveSet({"scritp-src": ("'self'",)})


@pytest.mark.parametrize("value", [("'self'",), "'self'"])
def test_a_flag_takes_only_true_or_false(value: Sequence[str] | str) -> None:
    with pytest.raises(InvalidDirectiveError, match="True or False"):
        _ = DirectiveSet({"upgrade-insecure-requests": value})


@pytest.mark.parametrize("value", [("csp",), "", True])
def test_report_to_takes_only_a_group_name(value: Sequence[str] | bool | str) -> None:
    with pytest.raises(InvalidDirectiveError, match="group name"):
        _ = DirectiveSet({"report-to": value})


@pytest.mark.parametrize("name", ["script-src", "sandbox", "report-uri", "trusted-types"])
@pytest.mark.parametrize("value", ["'self'", True, False])
def test_a_list_directive_refuses_a_single_value(name: str, value: bool | str) -> None:
    with pytest.raises(InvalidDirectiveError, match="list"):
        _ = DirectiveSet({name: value})


@pytest.mark.parametrize(
    "name", [*SOURCE_LISTS, *WITHOUT_FALLBACK, "report-uri", "require-trusted-types-for"]
)
def test_a_list_directive_needs_at_least_one_value(name: str) -> None:
    with pytest.raises(InvalidDirectiveError, match="at least one value"):
        _ = DirectiveSet({name: ()})


@pytest.mark.parametrize(
    "value",
    [
        "https://a.example\r\nSet-Cookie: x=1",
        "'self'; script-src *",
        "https://a.example,https://b.example",
        "https://a.example https://b.example",
        "https://a.example\t",
        "https://a.example/\x00",
        "https://a.example/\x7f",
        "https://bücher.example",
        "",
    ],
    ids=["line break", "semicolon", "comma", "space", "tab", "nul", "delete", "non-ascii", "empty"],
)
def test_a_source_a_header_cannot_carry_is_refused(value: str) -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = DirectiveSet({"script-src": ("'self'", value)})

    assert caught.value.directive == "script-src"
    assert repr(value) in caught.value.reason


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("report-to", "csp\r\nSet-Cookie: x=1"),
        ("report-to", "csp; script-src *"),
        ("report-to", "csp,other"),
        ("sandbox", ("allow-scripts allow-forms",)),
        ("trusted-types", ("default\x0b",)),
        ("report-uri", ("/_csp/report, https://evil.example",)),
    ],
    ids=[
        "group line break",
        "group semicolon",
        "group comma",
        "token space",
        "token control",
        "uri comma",
    ],
)
def test_a_token_a_header_cannot_carry_is_refused(name: str, value: Sequence[str] | str) -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = DirectiveSet({name: value})

    assert caught.value.directive == name


@pytest.mark.parametrize(
    "sources",
    [("'none'", "'self'"), ("https://cdn.example", "'NONE'"), ("'none'", "'none'")],
    ids=["first", "any case", "twice"],
)
def test_none_beside_another_value_is_refused(sources: Sequence[str]) -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = DirectiveSet({"script-src": sources})

    assert caught.value.directive == "script-src"


def test_none_beside_another_value_is_refused_in_a_list_of_tokens_too() -> None:
    with pytest.raises(InvalidDirectiveError) as caught:
        _ = DirectiveSet({"trusted-types": ("'none'", "default")})

    assert caught.value.directive == "trusted-types"


def test_a_value_made_of_any_visible_character_but_a_separator_is_kept() -> None:
    sources = ("'self'", "https://*.example.com:8443/a_b/c~d?e=f&g=h#i", "'sha256-ab+/c='", "data:")

    assert _header({"img-src": sources}) == f"img-src {' '.join(sources)}"


def test_signatures_are_appended_to_script_src_and_style_src() -> None:
    header = _header({"script-src": ("'self'",), "style-src": ("'self'",)}, NONCES)

    assert header == "script-src 'self' 'nonce-abc'; style-src 'self' 'nonce-def'"


def test_signatures_are_appended_to_the_elem_variants_too() -> None:
    header = _header({"script-src-elem": ("'self'",), "style-src-elem": ("'self'",)}, NONCES)

    assert header == "script-src-elem 'self' 'nonce-abc'; style-src-elem 'self' 'nonce-def'"


@pytest.mark.parametrize("name", ["script-src-attr", "style-src-attr", "img-src", "worker-src"])
def test_signatures_leave_every_other_directive_alone(name: str) -> None:
    assert _header({name: ("'self'",)}, NONCES) == f"{name} 'self'"


def test_a_signature_for_another_directive_is_ignored() -> None:
    header = _header({"img-src": ("'self'",)}, {"img-src": ["'nonce-abc'"]})

    assert header == "img-src 'self'"


def test_every_signature_is_appended_in_order() -> None:
    header = _header({"script-src": ("'self'",)}, {"script-src": ["'nonce-abc'", "'sha256-x='"]})

    assert header == "script-src 'self' 'nonce-abc' 'sha256-x='"


@pytest.mark.parametrize("name", ["script-src", "script-src-elem", "style-src", "style-src-elem"])
def test_a_directive_that_is_none_alone_stays_closed_to_signatures(name: str) -> None:
    assert _header({name: ("'none'",)}, NONCES) == f"{name} 'none'"


def test_none_alone_is_recognised_whatever_its_case() -> None:
    assert _header({"script-src": ("'NONE'",)}, NONCES) == "script-src 'NONE'"


def test_only_the_directive_open_to_signatures_is_signed() -> None:
    header = _header({"script-src": ("'none'",), "style-src": ("'self'",)}, NONCES)

    assert header == "script-src 'none'; style-src 'self' 'nonce-def'"


def test_a_directive_that_already_runs_inline_code_is_left_as_it_is() -> None:
    header = _header({"script-src": ("'self'", "'unsafe-inline'")}, NONCES)

    assert header == "script-src 'self' 'unsafe-inline'"


def test_a_directive_allowing_inline_code_beside_a_nonce_still_gets_the_signatures() -> None:
    header = _header({"script-src": ("'unsafe-inline'", "'nonce-x'")}, NONCES)

    assert header == "script-src 'unsafe-inline' 'nonce-x' 'nonce-abc'"


def test_missing_script_src_and_style_src_are_made_from_default_src() -> None:
    header = _header({"default-src": ("'self'",)}, NONCES)

    assert header == (
        "default-src 'self'; script-src 'self' 'nonce-abc'; style-src 'self' 'nonce-def'"
    )


def test_only_a_directive_with_signatures_is_made_from_default_src() -> None:
    header = _header({"default-src": ("'self'",)}, {"script-src": ["'nonce-abc'"]})

    assert header == "default-src 'self'; script-src 'self' 'nonce-abc'"


def test_nothing_is_made_from_a_default_src_that_is_none_alone() -> None:
    assert _header({"default-src": ("'none'",)}, NONCES) == "default-src 'none'"


def test_a_directive_set_beside_a_closed_default_src_is_still_signed() -> None:
    header = _header({"default-src": ("'none'",), "style-src": ("'self'",)}, NONCES)

    assert header == "default-src 'none'; style-src 'self' 'nonce-def'"


@pytest.mark.parametrize("signatures", [{}, {"script-src": [], "style-src": []}])
def test_nothing_is_made_from_default_src_without_signatures(
    signatures: Mapping[str, Sequence[str]],
) -> None:
    assert _header({"default-src": ("'self'",)}, signatures) == "default-src 'self'"


def test_nothing_is_made_from_a_default_src_that_already_runs_inline_code() -> None:
    header = _header({"default-src": ("'self'", "'unsafe-inline'")}, NONCES)

    assert header == "default-src 'self' 'unsafe-inline'"


def test_nothing_is_made_without_default_src() -> None:
    assert _header({"img-src": ("'self'",)}, NONCES) == "img-src 'self'"


@pytest.mark.parametrize(
    "directives",
    [
        {"default-src": ("'self'",)},
        {"script-src": ("'none'",), "style-src": ("'self'",)},
        {"default-src": ("'none'",), "script-src-elem": ("'self'",)},
    ],
)
def test_unsafe_inline_is_never_added(directives: Mapping[str, Sequence[str]]) -> None:
    assert "'unsafe-inline'" not in _header(directives, NONCES)


@pytest.mark.parametrize("name", FALLING_BACK_TO_DEFAULT_SRC)
def test_a_source_list_equal_to_default_src_is_left_out(name: str) -> None:
    assert _header({"default-src": ("'self'",), name: ("'self'",)}) == "default-src 'self'"


@pytest.mark.parametrize("name", FALLING_BACK_THROUGH_ANOTHER)
def test_a_source_list_falling_back_through_another_is_kept_when_equal(name: str) -> None:
    assert _header({"default-src": ("'self'",), name: ("'self'",)}) == (
        f"default-src 'self'; {name} 'self'"
    )


@pytest.mark.parametrize("name", WITHOUT_FALLBACK)
def test_a_source_list_without_fallback_is_kept_when_equal(name: str) -> None:
    assert _header({"default-src": ("'self'",), name: ("'self'",)}) == (
        f"default-src 'self'; {name} 'self'"
    )


def test_a_source_list_differing_from_default_src_is_kept() -> None:
    header = _header({"default-src": ("'self'",), "img-src": ("'self'", "data:")})

    assert header == "default-src 'self'; img-src 'self' data:"


def test_a_directive_equal_to_default_src_is_kept_when_it_gets_signatures() -> None:
    header = _header(
        {"default-src": ("'self'",), "script-src": ("'self'",)},
        {"script-src": ["'nonce-abc'"]},
    )

    assert header == "default-src 'self'; script-src 'self' 'nonce-abc'"
