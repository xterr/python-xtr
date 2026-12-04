"""The root every translation error derives from."""

from __future__ import annotations

__all__ = ["TranslationError"]


class TranslationError(Exception):
    """Base class for every error raised through the translation contract.

    Catch this to handle anything translating can go wrong with, whichever package raised it;
    catch a subclass to handle one cause.
    """
