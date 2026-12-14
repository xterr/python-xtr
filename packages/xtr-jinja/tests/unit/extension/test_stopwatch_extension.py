from __future__ import annotations

from xtr_stopwatch import Stopwatch

from xtr_jinja.extension.stopwatch_extension import StopwatchExtension
from xtr_jinja.extension.stopwatch_tag import STOPWATCH_ATTRIBUTE, StopwatchTag


def test_it_adds_the_stopwatch_tag() -> None:
    assert list(StopwatchExtension(Stopwatch()).get_tags()) == [StopwatchTag]


def test_the_tag_reaches_the_stopwatch_through_the_environment() -> None:
    stopwatch = Stopwatch()

    attributes = StopwatchExtension(stopwatch).get_environment_attributes()

    assert attributes == {STOPWATCH_ATTRIBUTE: stopwatch}


def test_disabled_it_hands_the_tag_no_stopwatch() -> None:
    attributes = StopwatchExtension(Stopwatch(), enabled=False).get_environment_attributes()

    assert attributes == {STOPWATCH_ATTRIBUTE: None}


def test_without_a_stopwatch_it_hands_the_tag_none() -> None:
    assert StopwatchExtension(None).get_environment_attributes() == {STOPWATCH_ATTRIBUTE: None}
