"""Configuration of which pages are isolated from other origins."""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field

from xtr_csp.exception import InvalidConfigurationError

from .cross_origin_path_config import CrossOriginPathConfig

__all__ = ["CrossOriginIsolationConfig"]


def _no_paths() -> dict[str, CrossOriginPathConfig]:
    return {}


@dataclass(frozen=True, slots=True)
class CrossOriginIsolationConfig:
    """The cross-origin policies of each path's pages.

    Each path pattern — a regular expression searched in the request's path —
    maps to the policies a page under it is sent; the first pattern matching
    wins:

    ```python
    CrossOriginIsolationConfig(
        paths={"^/editor/": CrossOriginPathConfig(coep="require-corp", coop="same-origin")}
    )
    ```

    With no path, no page is sent any of them.

    Attributes:
        paths: Each path pattern, mapped to its pages' policies.
    """

    paths: Mapping[str, CrossOriginPathConfig] = field(default_factory=_no_paths)

    def __post_init__(self) -> None:
        """Refuse a pattern that is not a regular expression.

        Raises:
            InvalidConfigurationError: Naming the pattern.
        """
        for pattern in self.paths:
            try:
                _ = re.compile(pattern)
            except re.error as error:
                raise InvalidConfigurationError(
                    "cross_origin_isolation.paths",
                    f"{pattern!r} is not a regular expression: {error}",
                ) from error
