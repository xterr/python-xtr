from __future__ import annotations

import pytest

from xtr_csp.violation.filter import (
    CustomRulesNoiseDetector,
    InjectedScriptsNoiseDetector,
    NoiseDetectorInterface,
    SchemesNoiseDetector,
)


@pytest.mark.parametrize(
    "detector",
    [
        SchemesNoiseDetector(),
        InjectedScriptsNoiseDetector(),
        CustomRulesNoiseDetector({"evil.example": ("*",)}),
    ],
    ids=["schemes", "injected_scripts", "custom_rules"],
)
def test_every_detector_is_recognised_as_one(detector: object) -> None:
    assert isinstance(detector, NoiseDetectorInterface)


def test_an_object_that_tells_no_noise_is_not_a_detector() -> None:
    assert not isinstance(object(), NoiseDetectorInterface)
