"""What one request to Gotenberg sends: its form fields, its files and its headers."""

from __future__ import annotations

import json
from collections.abc import Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Final, cast, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError, JsonEncodingError

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["Payload"]

_FILES: Final = "files"
_DOWNLOAD_FROM: Final = "downloadFrom"


@final
@dataclass(frozen=True, slots=True)
class Payload:
    """The form and the headers of one request, written the way Gotenberg reads them.

    ``body`` is what an HTTP client takes as a multipart form: each field's name mapped to
    its text, or to the file sent under it. ``headers`` are those that say how Gotenberg
    handles the request. Both keep the order the builder set them in. How the request is
    sent — the boundary, the answer read unbuffered — is the client's, not written here.

    A form holds one part per name, while a request often carries several files. Gotenberg
    reads a file by its file name, whatever field it arrives under, so the first file goes
    under ``files`` and each further one under a numbered name of its own: ``files_1``,
    ``files_2``. Any other field a file is sent under — ``archives``, which Gotenberg
    unpacks — is read by its name, so it holds a single file.
    """

    body: Mapping[str, str | MultipartFile]
    headers: Mapping[str, str]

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
        left out, and so is a ``downloadFrom`` holding no download.

        Args:
            fields: The form fields, each a name and its value, in the order to send them.
                A name given again takes the place of the text it held; a file given
                again under ``files`` is one more file.
            headers: The headers, each a name and its value.

        Returns:
            The payload to hand to the client.

        Raises:
            InvalidBuilderConfigurationError: When a value is of a kind no form field or
                header can hold, or a second file is sent under a name other than ``files``.
            JsonEncodingError: When a list or an object holds what JSON cannot write.
        """
        body: dict[str, str | MultipartFile] = {}
        for field, value in fields:
            if _is_left_out(field, value):
                continue
            if isinstance(value, MultipartFile):
                body[_part_name(body, field)] = value
            else:
                body[field] = _text(field, value)

        return cls(
            body,
            {name: _text(name, value) for name, value in headers if value is not None},
        )


def _is_left_out(field: str, value: object) -> bool:
    """Tell whether ``field`` is better not sent than sent holding ``value``."""
    # Nothing to download is said by not sending the field, which Gotenberg answers with a
    # 400 when it is empty.
    return value is None or (field == _DOWNLOAD_FROM and value in ([], ()))


def _part_name(body: Mapping[str, object], field: str) -> str:
    """Return the name one more file sent as ``field`` goes under: each part needs its own.

    Raises:
        InvalidBuilderConfigurationError: When ``field`` already holds a part and is not
            ``files``: Gotenberg reads it by its name, so the file cannot go under another.
    """
    if field not in body:
        return field
    if field != _FILES:
        raise InvalidBuilderConfigurationError(
            f"A request carries one file under '{field}', and a second one was given: only "
            f"files sent under '{_FILES}' can each take a name of their own"
        )
    number = 1
    while f"{_FILES}_{number}" in body:
        number += 1

    return f"{_FILES}_{number}"


def _text(name: str, value: object) -> str:
    """Return ``value`` as the text Gotenberg reads under ``name``.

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
            return _json(name, cast("object", value))
        case _:
            raise InvalidBuilderConfigurationError(
                f"'{name}' holds a {type(value).__name__}, which cannot be sent as it is: "
                "want text, a number, a boolean, a list, a tuple or a dict"
            )


def _json(name: str, value: object) -> str:
    """Return ``value`` as compact JSON text.

    Raises:
        JsonEncodingError: When ``value`` holds what JSON has no form for.
    """
    try:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError) as error:
        raise JsonEncodingError(f"'{name}' cannot be written as JSON: {error}") from error
