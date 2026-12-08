"""The shipped catalogue of the second step's messages is readable as a package resource."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from importlib.resources import files
from typing import TYPE_CHECKING, Final, cast

from xtr_security_core.exception import AuthenticationError

import xtr_security_two_factor.exception as errors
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


def test_the_catalogue_carries_the_public_text_of_every_error_a_user_meets() -> None:
    shown = {
        error.MESSAGE_KEY
        for error in cast("Mapping[str, object]", vars(errors)).values()
        if isinstance(error, type)
        and issubclass(error, AuthenticationError)
        and issubclass(error, TwoFactorError)
    }

    assert sorted(_sources()) == sorted(shown)
