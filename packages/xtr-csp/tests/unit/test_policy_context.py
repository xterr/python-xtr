from __future__ import annotations

import pytest

from xtr_csp import NonceGenerator, PolicyContext, ShaComputer
from xtr_csp.exception import InvalidInlineContentError, PolicySealedError

# The sha256 of the text alert(1), as a browser computes it.
ALERT_HASH = "sha256-bhHHL3z2vDgxUt0W3dWQOrprscmda2Y5pLsLg4GF+pI="


def _context() -> PolicyContext:
    return PolicyContext(NonceGenerator(), ShaComputer("sha256"))


def test_a_fresh_context_has_issued_no_nonce() -> None:
    assert not _context().nonce_issued()


def test_a_fresh_context_has_no_signatures() -> None:
    assert _context().signatures() == {}


def test_asking_for_a_nonce_issues_one() -> None:
    context = _context()

    _ = context.nonce("script")

    assert context.nonce_issued()


def test_the_nonce_is_minted_once_per_request() -> None:
    context = _context()

    assert context.nonce("script") == context.nonce("script")


def test_scripts_and_styles_share_the_one_nonce() -> None:
    context = _context()

    assert context.nonce("script") == context.nonce("style")


def test_two_requests_get_different_nonces() -> None:
    assert _context().nonce("script") != _context().nonce("script")


def test_a_script_nonce_signs_script_src_quoted() -> None:
    context = _context()

    nonce = context.nonce("script")

    assert context.signatures() == {"script-src": [f"'nonce-{nonce}'"]}


def test_a_style_nonce_signs_style_src_quoted() -> None:
    context = _context()

    nonce = context.nonce("style")

    assert context.signatures() == {"style-src": [f"'nonce-{nonce}'"]}


def test_asking_twice_signs_once() -> None:
    context = _context()

    nonce = context.nonce("script")
    _ = context.nonce("script")

    assert context.signatures() == {"script-src": [f"'nonce-{nonce}'"]}


def test_a_hash_is_added_quoted_to_its_directive() -> None:
    context = _context()

    context.add_hash("style-src", ALERT_HASH)

    assert context.signatures() == {"style-src": [f"'{ALERT_HASH}'"]}


def test_the_same_hash_added_twice_is_signed_once() -> None:
    context = _context()

    context.add_hash("script-src", ALERT_HASH)
    context.add_hash("script-src", ALERT_HASH)

    assert context.signatures() == {"script-src": [f"'{ALERT_HASH}'"]}


def test_an_inline_script_is_signed_by_its_hash() -> None:
    context = _context()

    context.add_script("<script>alert(1)</script>")

    assert context.signatures() == {"script-src": [f"'{ALERT_HASH}'"]}


def test_an_inline_style_is_signed_by_its_hash() -> None:
    context = _context()

    context.add_style("<style>alert(1)</style>")

    assert context.signatures() == {"style-src": [f"'{ALERT_HASH}'"]}


def test_hashes_follow_the_configured_algorithm() -> None:
    context = PolicyContext(NonceGenerator(), ShaComputer("sha384"))

    context.add_script("<script>alert(1)</script>")

    assert context.signatures()["script-src"][0].startswith("'sha384-")


def test_inline_code_that_is_not_one_element_is_refused() -> None:
    with pytest.raises(InvalidInlineContentError):
        _context().add_script("<p>alert(1)</p>")


def test_signatures_keep_the_order_they_were_added_in() -> None:
    context = _context()

    context.add_script("<script>alert(1)</script>")
    nonce = context.nonce("script")

    assert context.signatures() == {"script-src": [f"'{ALERT_HASH}'", f"'nonce-{nonce}'"]}


def test_the_signatures_handed_out_are_a_copy() -> None:
    context = _context()
    context.add_hash("script-src", ALERT_HASH)

    context.signatures()["script-src"].append("'nonce-forged'")

    assert context.signatures() == {"script-src": [f"'{ALERT_HASH}'"]}


def test_a_hash_after_the_seal_is_refused() -> None:
    context = _context()
    context.seal()

    with pytest.raises(PolicySealedError) as caught:
        context.add_hash("script-src", ALERT_HASH)

    assert caught.value.directive == "script-src"


def test_an_inline_script_after_the_seal_is_refused() -> None:
    context = _context()
    context.seal()

    with pytest.raises(PolicySealedError, match="streamed response"):
        context.add_script("<script>alert(1)</script>")


def test_an_inline_style_after_the_seal_is_refused() -> None:
    context = _context()
    context.seal()

    with pytest.raises(PolicySealedError) as caught:
        context.add_style("<style>alert(1)</style>")

    assert caught.value.directive == "style-src"


def test_the_nonce_minted_before_the_seal_is_returned_after_it() -> None:
    context = _context()
    nonce = context.nonce("script")
    context.seal()

    assert context.nonce("style") == nonce


def test_a_nonce_asked_for_after_the_seal_still_comes_back() -> None:
    context = _context()
    context.seal()

    assert context.nonce("script")
