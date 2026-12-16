"""The CSS media type Chromium renders the page for."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import EmulatedMediaType

__all__ = ["EmulatedMediaTypeBehavior"]

_EMULATED_MEDIA_TYPE: Final = "emulatedMediaType"


class EmulatedMediaTypeBehavior(BuilderInterface, ABC):
    """The CSS media type the page sees, sent as ``emulatedMediaType``.

    Its ``@media`` rules follow it, so a page styled for the screen alone is printed as it
    looks there.
    """

    @configuration_node
    def emulated_media_type(self, media_type: EmulatedMediaType) -> Self:
        """Give the media type the page sees.

        Args:
            media_type: ``screen`` or ``print``.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_EMULATED_MEDIA_TYPE, media_type)
        return self
