"""The name a stage gives an uploaded file by: the one Gotenberg keys the upload by."""

from __future__ import annotations

import unicodedata
from typing import TYPE_CHECKING, Final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

__all__ = ["file_reference", "sanitized_filename"]

_SEPARATORS: Final = ("/", "\\")
_CONTROL_CHARACTERS: Final = dict.fromkeys([*range(0x20), 0x7F])
"""Each C0 control character and DEL, mapped to nothing: what ``str.translate`` drops."""


def sanitized_filename(name: str) -> str:
    """Return the name Gotenberg keys an upload sent as ``name`` by.

    Gotenberg keeps what follows the last separator of either kind, drops the control
    characters and composes what is left to NFC. A stage naming the upload any other way —
    with a directory, or decomposed as some file systems hand names out — is answered with a
    400, the file it names never found.
    """
    last = max(name.rfind(separator) for separator in _SEPARATORS)
    return unicodedata.normalize("NFC", name[last + 1 :].translate(_CONTROL_CHARACTERS))


def file_reference(file: MultipartFile) -> str:
    """Return the name a stage gives ``file`` by, so Gotenberg finds the upload it names.

    Raises:
        InvalidBuilderConfigurationError: When nothing of the file's name is left once
            sanitized: Gotenberg would find no upload by it.
    """
    name = sanitized_filename(file.filename)
    if not name:
        raise InvalidBuilderConfigurationError(
            f"The file {file.filename!r} holds no name once its control characters are "
            "dropped, so no stage can name it: give it a name such as 'cover.pdf'"
        )
    return name
