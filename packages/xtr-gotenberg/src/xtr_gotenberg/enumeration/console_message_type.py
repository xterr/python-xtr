"""The kinds of message a page writes to the browser console."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["ConsoleMessageType"]


@unique
class ConsoleMessageType(StrEnum):
    """A kind of message a page writes to the browser console.

    A conversion can be made to fail when the page writes one of the kinds it lists, so a page
    that logs an error is not turned into a document that silently lacks what failed.
    """

    LOG = "log"
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    ASSERT = "assert"
