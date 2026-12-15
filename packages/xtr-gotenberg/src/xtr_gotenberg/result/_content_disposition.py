"""The ``Content-Disposition`` header: the name read out of one, and one written for a name.

Gotenberg names the file it answers with in this header, twice when the name is not all
ASCII — a stand-in any client reads, then the name in full, encoded as RFC 8187 says:
``filename="r_sum_.pdf"; filename*=UTF-8''r%C3%A9sum%C3%A9.pdf``. A file passed on to a browser
is named the same way.
"""

from __future__ import annotations

import re
from email.message import Message
from email.utils import collapse_rfc2231_value
from typing import TYPE_CHECKING, Final
from urllib.parse import quote

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_gotenberg.enumeration import Disposition

__all__ = ["disposition_header", "file_name_in"]

_HEADER: Final = "content-disposition"
_FILENAME: Final = "filename"

# What an ASCII stand-in cannot hold: anything but printable ASCII.
_NOT_PRINTABLE_ASCII: Final = re.compile(r"[^\x20-\x7e]")
# What would end a quoted string, or escape what follows.
_QUOTED_SPECIAL: Final = re.compile(r'(["\\])')

type _Parameter = str | tuple[str | None, str | None, str]
"""A header parameter as the standard library decodes it: text, or — for one written as
RFC 2231 and RFC 8187 say — its charset, its language and its text."""


def file_name_in(header: str) -> str | None:
    """Read the name of the file out of a ``Content-Disposition`` header.

    The name written in full (``filename*``) is preferred to its stand-in (``filename``)
    wherever in the header it comes, as RFC 6266 asks of whoever reads both.

    Args:
        header: The value of the header.

    Returns:
        The name, or ``None`` when the header names no file.
    """
    message = Message()
    message[_HEADER] = header
    # The standard library types every parameter as text, though one written in full comes
    # back as the triple it was decoded from.
    parameters: Sequence[tuple[str, _Parameter]] = message.get_params([], _HEADER)
    names = [value for name, value in parameters if name.lower() == _FILENAME]
    preferred = [value for value in names if isinstance(value, tuple)] or names
    if not preferred:
        return None

    return collapse_rfc2231_value(preferred[0]) or None


def disposition_header(disposition: Disposition, file_name: str | None) -> str:
    """Write the ``Content-Disposition`` header a file is passed on with.

    Args:
        disposition: Whether a browser shows the file or saves it.
        file_name: The name of the file, or ``None`` to name none.

    Returns:
        The value of the header. A name that is not all printable ASCII is written twice:
        as a stand-in with ``_`` for what ASCII cannot hold, then in full as RFC 8187 says.
    """
    if file_name is None:
        return disposition.value

    stand_in = _NOT_PRINTABLE_ASCII.sub("_", file_name)
    quoted = _QUOTED_SPECIAL.sub(r"\\\1", stand_in)
    header = f'{disposition.value}; filename="{quoted}"'
    if stand_in == file_name:
        return header

    return f"{header}; filename*=UTF-8''{quote(file_name, safe='')}"
