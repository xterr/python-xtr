"""Dropping the violation reports that are noise before anyone reads them.

- :class:`NoiseDetectorInterface` — tells whether one report is noise.
- :class:`SchemesNoiseDetector` — what extensions and the browser load.
- :class:`InjectedScriptsNoiseDetector` — inline scripts extensions inject.
- :class:`CustomRulesNoiseDetector` — the domains and URLs the application
  dismissed.
- :class:`Filter` — every detector, asked in turn.
"""

from __future__ import annotations

from .custom_rules_noise_detector import CustomRulesNoiseDetector
from .filter import Filter
from .injected_scripts_noise_detector import InjectedScriptsNoiseDetector
from .noise_detector_interface import NoiseDetectorInterface
from .schemes_noise_detector import SchemesNoiseDetector

__all__ = [
    "CustomRulesNoiseDetector",
    "Filter",
    "InjectedScriptsNoiseDetector",
    "NoiseDetectorInterface",
    "SchemesNoiseDetector",
]
