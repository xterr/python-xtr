"""The shipped catalogue of the second step's messages is readable as a package resource.

It carries every text the step shows a user in English: the public text of
every error a sign-in meets, the messages the step's routes answer, and the
emails sent by default. A key missing from it would still be shown, untranslated
in every language; a key nobody shows would be translated for nothing.
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from importlib.resources import files
from typing import TYPE_CHECKING, Final, cast

from xtr_security_core.exception import AuthenticationError

import xtr_security_two_factor.exception as errors
from xtr_security_two_factor.bundle import EmailConfig
from xtr_security_two_factor.controller import _messages
from xtr_security_two_factor.exception import TwoFactorError

if TYPE_CHECKING:
    from collections.abc import Mapping

_XLIFF_12_NAMESPACE: Final = "urn:oasis:names:tc:xliff:document:1.2"

#: The catalogue of the messages in English, the language they are written in.
_ENGLISH: Final = f"{TwoFactorError.TRANSLATION_DOMAIN}.en.xlf"


def _catalogue() -> ET.Element:
    resource = files("xtr_security_two_factor").joinpath("translations", _ENGLISH)
    return ET.fromstring(resource.read_text(encoding="utf-8"))  # noqa: S314 -- a file this package ships


def _sources() -> list[str]:
    return [str(source.text) for source in _catalogue().iter(f"{{{_XLIFF_12_NAMESPACE}}}source")]


def test_the_catalogue_reads_as_xliff_12() -> None:
    root = _catalogue()

    assert root.tag == f"{{{_XLIFF_12_NAMESPACE}}}xliff"
    assert root.get("version") == "1.2"


def _emails() -> set[str]:
    """Return the default templates of the emails, as the container hands them over."""
    email = EmailConfig()
    # A configuration string escapes a placeholder's percent signs; the
    # container reads them back to one each, and that is the key translated.
    templates = (
        email.subject,
        email.text_template,
        email.notice_subject,
        email.notice_text_template,
    )
    return {template.replace("%%", "%") for template in templates}


def test_the_catalogue_carries_every_text_the_step_shows_and_no_other() -> None:
    shown = {
        error.MESSAGE_KEY
        for error in cast("Mapping[str, object]", vars(errors)).values()
        if isinstance(error, type)
        and issubclass(error, AuthenticationError)
        and issubclass(error, TwoFactorError)
    }
    answered = {cast("str", getattr(_messages, name)) for name in _messages.__all__}

    assert sorted(_sources()) == sorted(shown | answered | _emails())


def test_no_text_is_carried_twice() -> None:
    sources = _sources()

    assert len(sources) == len(set(sources))
