"""The answers Gotenberg gives a request, written out for a test.

Each is handed over as the Gotenberg client hands Gotenberg's over: its head in, its body
read once and kept nowhere, so a result reads it exactly as it reads a real one.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Self, assert_never, final

from xtr_http_client import MockResponse

from xtr_gotenberg.enumeration import Disposition
from xtr_gotenberg.result._content_disposition import disposition_header
from xtr_gotenberg.version import version_policy

from ._guessed_type import guessed_type

__all__ = ["AnsweredFile", "acknowledgement"]

# Where the answers claim to come from: a name reserved for tests, never resolved.
_SERVER: Final = "http://gotenberg.test/"
_NO_CONTENT: Final = 204
# Gotenberg names the release it runs on every answer.
_RELEASE: Final = {"Gotenberg-Version": str(version_policy.PINNED)}


@final
@dataclass(frozen=True, slots=True)
class AnsweredFile:
    """A file Gotenberg answers with: read once, and handed out whole with every answer.

    Attributes:
        content: The bytes of the file.
        file_name: The name Gotenberg gives it.
        content_type: Its type.
    """

    content: bytes
    file_name: str
    content_type: str

    @classmethod
    def of(
        cls, content: bytes | os.PathLike[str], file_name: str, content_type: str | None
    ) -> Self:
        """Take the file a test describes: its bytes, or the path of a file holding them.

        Args:
            content: The bytes, or the path of the file to read them from now.
            file_name: The name Gotenberg gives the file.
            content_type: Its type; ``None`` takes the one its name suggests.

        Returns:
            The file, read.
        """
        match content:
            case bytes():
                whole = content
            case os.PathLike():
                whole = Path(content).read_bytes()
            case _:  # pragma: no cover -- exhaustive over what a file is given as
                assert_never(content)

        return cls(whole, file_name, content_type or guessed_type(file_name))

    def response(self) -> MockResponse:
        """Return Gotenberg's answer carrying the file, as a download under its name."""
        headers = {
            "Content-Type": self.content_type,
            "Content-Disposition": disposition_header(Disposition.ATTACHMENT, self.file_name),
            **_RELEASE,
        }

        return _handed_over(MockResponse(self.content, {"response_headers": headers}))


def acknowledgement() -> MockResponse:
    """Return Gotenberg's answer to a request naming a webhook: no content, at once."""
    answer = MockResponse(b"", {"http_code": _NO_CONTENT, "response_headers": dict(_RELEASE)})

    return _handed_over(answer)


def _handed_over(answer: MockResponse) -> MockResponse:
    """``answer`` as the client hands it over: issued for a post, its body not kept."""
    return answer.issue("POST", _SERVER, {"buffer": False})
