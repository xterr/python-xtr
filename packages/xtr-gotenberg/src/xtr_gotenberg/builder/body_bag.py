"""The form fields and files one request sends."""

from __future__ import annotations

from typing import final

from ._bag import Bag

__all__ = ["BodyBag"]


@final
class BodyBag(Bag):
    """The form fields and files of one request, each under the name Gotenberg reads.

    A value is held as the builder was given it — a boolean, a list of cookies, the files
    to convert — and only turned into what is sent when the payload is built.
    """

    __slots__ = ()
