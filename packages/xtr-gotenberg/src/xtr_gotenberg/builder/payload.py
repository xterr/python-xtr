"""What one request to Gotenberg sends: its form fields, its files and its headers."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from typing import TYPE_CHECKING, Final, cast, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError, JsonEncodingError
from xtr_gotenberg.stage._file_reference import sanitized_filename

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["Payload"]

_DOWNLOAD_FROM: Final = "downloadFrom"
_ARCHIVES: Final = "archives"


@final
@dataclass(frozen=True, slots=True)
class Payload:
    """The form and the headers of one request, written the way Gotenberg reads them.

    ``body`` is what an HTTP client takes as a multipart form: each field's name mapped to
    its text, or to the files sent under it — a tuple, each file a part of its own under
    that one name, in the order they were given, which is how any number of them go under
    ``files``, or of archives under ``archives``. ``headers`` are those that say how
    Gotenberg handles the request. Both keep the order the builder set them in. How the
    request is sent — the boundary, the answer read unbuffered — is the client's, not
    written here.
    """

    # Neither is shown by repr: the body may hold passwords and key bytes, the headers a
    # webhook's credentials, and a repr ends up in logs and error messages.
    body: Mapping[str, str | tuple[MultipartFile, ...]] = dataclass_field(repr=False)
    headers: Mapping[str, str] = dataclass_field(repr=False)

    @classmethod
    def create(
        cls,
        fields: Iterable[tuple[str, object]],
        headers: Iterable[tuple[str, object]],
    ) -> Payload:
        """Write out the form fields and the headers a builder produced.

        Text goes as it is, a boolean as ``true`` or ``false``, a number as its digits, an
        enumeration member — text or a number itself — as its value, and a list, a tuple or
        a ``dict`` as JSON text, the values inside it keeping their JSON types. A
        :class:`~xtr_http_client_contracts.MultipartFile` is sent as a file. ``None`` is
        left out, and so is a ``downloadFrom`` holding no download. A header is written in
        ASCII, as the HTTP client writes every header: its JSON is escaped, and any other text
        outside ASCII is refused.

        Gotenberg keys every file it is sent by its name — sanitized the way it sanitizes
        it, whatever the field the file came under — and a stage or a page finds a file by
        that name alone. Two files sent under one name are therefore refused, rather than
        leave Gotenberg to rename the second one and the request to name the first. An
        archive is the one exception: Gotenberg unpacks it, and keys its entries, not it.

        Args:
            fields: The form fields, each a name and its value, in the order to send them.
                A name given again takes the place of what it held, but a file given under
                a name already holding files is one more file sent under it.
            headers: The headers, each a name and its value.

        Returns:
            The payload to hand to the client.

        Raises:
            InvalidBuilderConfigurationError: When a value is of a kind no form field or
                header can hold, a header holds text outside ASCII, or two files are sent
                under one name.
            JsonEncodingError: When a list or an object holds what JSON cannot write.
        """
        body: dict[str, str | tuple[MultipartFile, ...]] = {}
        uploaded: set[str] = set()
        for field, value in fields:
            if _is_left_out(field, value):
                continue
            if isinstance(value, MultipartFile):
                if field != _ARCHIVES:
                    _keep_unique(uploaded, value)
                held = body.get(field)
                body[field] = (*held, value) if isinstance(held, tuple) else (value,)
            else:
                body[field] = _text(field, value)

        return cls(
            body,
            {name: _header_text(name, value) for name, value in headers if value is not None},
        )


def _keep_unique(uploaded: set[str], file: MultipartFile) -> None:
    """Add the name Gotenberg keys ``file`` by to ``uploaded``, which must not hold it yet.

    Raises:
        InvalidBuilderConfigurationError: When another file is sent under that name.
    """
    name = sanitized_filename(file.filename)
    if name in uploaded:
        raise InvalidBuilderConfigurationError(
            f"Two files are uploaded as {name!r}, and Gotenberg keys each upload by its name: "
            "give each file a name of its own"
        )
    uploaded.add(name)


def _is_left_out(field: str, value: object) -> bool:
    """Tell whether ``field`` is better not sent than sent holding ``value``."""
    # Nothing to download is said by not sending the field, which Gotenberg answers with a
    # 400 when it is empty.
    return value is None or (field == _DOWNLOAD_FROM and value in ([], ()))


def _header_text(name: str, value: object) -> str:
    """Return ``value`` as the text of the header ``name``, which is ASCII.

    The HTTP client writes a header in ASCII only. JSON is written escaped, which Gotenberg
    reads back whole; any other text outside ASCII cannot be sent.

    Raises:
        InvalidBuilderConfigurationError: When ``value`` is of a kind that has no text form,
            or text holding a character outside ASCII, which the error names — not the
            value, as a header may carry a credential.
        JsonEncodingError: When it is a list or an object JSON cannot write.
    """
    text = _text(name, value, ascii_only=True)
    outside = next((character for character in text if not character.isascii()), None)
    if outside is not None:
        raise InvalidBuilderConfigurationError(
            f"'{name}' is sent as an HTTP header, which the HTTP client writes in ASCII only, "
            f"and it holds {outside!r}: give it in ASCII"
        )
    return text


def _text(name: str, value: object, *, ascii_only: bool = False) -> str:
    """Return ``value`` as the text Gotenberg reads under ``name``.

    Args:
        name: The form field or the header the value is sent under.
        value: What it holds.
        ascii_only: Whether JSON is written in ASCII, its other characters escaped, as a
            header needs; a form field takes it as it is, in UTF-8.

    Raises:
        InvalidBuilderConfigurationError: When ``value`` is of a kind that has no text form
            here: a normalizer has to turn it into one that has.
        JsonEncodingError: When it is a list or an object JSON cannot write.
    """
    match value:
        case bool():
            return "true" if value else "false"
        # An enumeration member is text or a number too, and is written as its value.
        case str() | int() | float():
            return str(value)
        case list() | tuple() | dict():
            # Narrowed to a container of items nobody typed; JSON takes whatever it holds.
            return _json(name, cast("object", value), ascii_only=ascii_only)
        case _:
            raise InvalidBuilderConfigurationError(
                f"'{name}' holds a {type(value).__name__}, which cannot be sent as it is: "
                "want text, a number, a boolean, a list, a tuple or a dict"
            )


def _json(name: str, value: object, *, ascii_only: bool) -> str:
    """Return ``value`` as compact JSON text, escaped to ASCII when ``ascii_only``.

    Raises:
        JsonEncodingError: When ``value`` holds what JSON has no form for.
    """
    try:
        return json.dumps(value, ensure_ascii=ascii_only, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as error:
        raise JsonEncodingError(f"'{name}' cannot be written as JSON: {error}") from error
