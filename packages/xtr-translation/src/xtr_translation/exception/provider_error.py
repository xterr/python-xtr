"""A translation provider that failed to pull or push messages."""

from __future__ import annotations

from typing import override

from xtr_translation_contracts import TranslationError

from .provider_error_interface import ProviderErrorInterface

__all__ = ["ProviderError"]


class ProviderError(TranslationError, ProviderErrorInterface):
    """A provider refused a request, or answered one with something unusable."""

    _debug: str

    def __init__(self, message: str, *, debug: str = "") -> None:
        """Say what failed, keeping the trace of the exchange.

        Args:
            message: What failed.
            debug: The trace of the request and the answer, as the HTTP client recorded it.
        """
        super().__init__(message)
        self._debug = debug

    @property
    @override
    def debug(self) -> str:
        """The trace of the exchange that failed, or ``""`` when none was recorded."""
        return self._debug
