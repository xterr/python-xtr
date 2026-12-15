"""Whether Chromium waits for the page's network to settle before rendering it."""

from __future__ import annotations

from abc import ABC
from typing import Final, Self

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import configuration_node

__all__ = ["PerformanceModeBehavior"]

_SKIP_NETWORK_IDLE_EVENT: Final = "skipNetworkIdleEvent"
_SKIP_NETWORK_ALMOST_IDLE_EVENT: Final = "skipNetworkAlmostIdleEvent"


class PerformanceModeBehavior(BuilderInterface, ABC):
    """Whether Chromium renders at once, or waits for the page's network to go quiet.

    Gotenberg skips both waits unless told, which renders fast; a page fetching its content
    after it loads is rendered only once that content arrived by waiting for one of them.
    """

    @configuration_node
    def skip_network_idle_event(self, skip: bool = True) -> Self:
        """Say whether to render without waiting for the network to go idle.

        Args:
            skip: ``False`` waits until no request has been open for a while.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_SKIP_NETWORK_IDLE_EVENT, skip)
        return self

    @configuration_node
    def skip_network_almost_idle_event(self, skip: bool = True) -> Self:
        """Say whether to render without waiting for the network to go almost idle.

        Args:
            skip: ``False`` waits until at most two requests are left open — a page holding a
                long-polling or analytics connection never goes fully idle.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_SKIP_NETWORK_ALMOST_IDLE_EVENT, skip)
        return self
