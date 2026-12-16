"""The CSS media features Chromium renders the page with."""

from __future__ import annotations

from abc import ABC
from collections.abc import Mapping
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node

__all__ = ["EmulatedMediaFeaturesBehavior"]

_EMULATED_MEDIA_FEATURES: Final = "emulatedMediaFeatures"


class EmulatedMediaFeaturesBehavior(BuilderInterface, ABC):
    """CSS media features the page sees, sent as the ``emulatedMediaFeatures`` JSON object.

    A page's ``@media`` rules then match them: ``{"prefers-color-scheme": "dark"}`` prints
    its dark theme.
    """

    @configuration_node
    def emulated_media_features(self, features: Mapping[str, str]) -> Self:
        """Give the media features the page sees, in place of any given before.

        Args:
            features: Each feature's name and value, copied now. None at all leaves
                Chromium's own.

        Returns:
            This builder.
        """
        if features:
            self.get_body_bag().set(_EMULATED_MEDIA_FEATURES, dict(features))
        else:
            self.get_body_bag().unset(_EMULATED_MEDIA_FEATURES)
        return self
