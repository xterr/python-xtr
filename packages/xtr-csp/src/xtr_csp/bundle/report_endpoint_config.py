"""Configuration of the endpoint browsers send violation reports to."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Final

from xtr_logging_contracts import InvalidLevelError, Level

from xtr_csp.exception import InvalidConfigurationError
from xtr_csp.violation.filter import (
    CustomRulesNoiseDetector,
    InjectedScriptsNoiseDetector,
    NoiseDetectorInterface,
    SchemesNoiseDetector,
)

__all__ = ["ReportEndpointConfig"]

#: Each noise detector a configuration may select, by the name it selects it with.
_FILTERS: Final[Mapping[str, type[NoiseDetectorInterface]]] = {
    "schemes": SchemesNoiseDetector,
    "injected_scripts": InjectedScriptsNoiseDetector,
}


def _no_rules() -> dict[str, tuple[str, ...]]:
    return {}


@dataclass(frozen=True, slots=True)
class ReportEndpointConfig:
    """How the violation report endpoint treats what browsers send it.

    The endpoint answers ``POST /_csp/report`` once an application's routes
    file includes the ``csp_report`` resource; a policy sends reports there
    through ``report-uri``, or through ``report-to`` and a reporting endpoint.
    Each report no detector calls noise is dispatched as a ``ReportEvent`` and
    logged on the ``csp`` channel.

    ```python
    ReportEndpointConfig(
        log_level="warning",
        dismiss={"ads.example": ("script-src-elem",), "/^https://cdn[.]tracker//": ("*",)},
    )
    ```

    Attributes:
        log_level: The level each report kept is logged at, by name.
        filters: The noise detectors selected: ``schemes`` drops what
            extensions and the browser load, ``injected_scripts`` the inline
            scripts extensions inject.
        dismiss: The domains — or, between slashes, regular expressions of
            URLs — whose reports are dropped, each mapped to the directives
            it is dropped for; ``("*",)`` is every directive.
    """

    log_level: str = "notice"
    filters: tuple[str, ...] = ("schemes", "injected_scripts")
    dismiss: Mapping[str, tuple[str, ...]] = field(default_factory=_no_rules)

    def __post_init__(self) -> None:
        """Refuse a level, a detector or a dismiss rule that does not exist.

        Raises:
            InvalidConfigurationError: Naming the setting at fault.
        """
        try:
            _ = Level.from_name(self.log_level)
        except InvalidLevelError:
            raise InvalidConfigurationError(
                "log_level", f"{self.log_level!r} is not a log level"
            ) from None
        for name in self.filters:
            if name not in _FILTERS:
                raise InvalidConfigurationError(
                    "filters", f"{name!r} is none of {', '.join(_FILTERS)}"
                )
        _ = CustomRulesNoiseDetector(self.dismiss)

    def noise_detectors(self) -> tuple[type[NoiseDetectorInterface], ...]:
        """Return the noise detectors :attr:`filters` selects, in its order."""
        return tuple(_FILTERS[name] for name in self.filters)
