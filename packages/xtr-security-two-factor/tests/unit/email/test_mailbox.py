"""Reading an address as the mailbox it delivers to, so two spellings of one count once."""

from __future__ import annotations

import sys

import pytest

from xtr_security_two_factor.email._mailbox import mailbox_of


def test_the_address_is_lower_cased() -> None:
    assert mailbox_of(" Ada@Example.COM ") == "ada@example.com"


def test_a_tag_of_the_mailbox_is_dropped() -> None:
    assert mailbox_of("ada+codes@example.com") == "ada@example.com"


def test_an_international_domain_is_written_as_the_mail_system_routes_it() -> None:
    assert (
        mailbox_of("ada@BÜCHER.de") == mailbox_of("ada@xn--bcher-kva.de") == "ada@xn--bcher-kva.de"
    )


def test_a_quoted_mailbox_is_read_without_its_quotes() -> None:
    assert mailbox_of('"Ada+codes"@example.com') == "ada@example.com"


def test_text_that_is_no_address_is_read_as_it_stands() -> None:
    assert mailbox_of("No-Address") == "no-address"


def test_without_the_mailer_extra_the_domain_is_read_as_typed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setitem(sys.modules, "xtr_mime", None)

    assert mailbox_of("Ada+x@Example.com") == "ada@example.com"
