"""What a sign-in's signature counter is checked against.

A :class:`CounterCheckerInterface` decides what a counter that did not rise
means; :class:`ThrowExceptionIfInvalid` refuses the sign-in.
"""

from __future__ import annotations

from .counter_checker_interface import CounterCheckerInterface
from .throw_exception_if_invalid import ThrowExceptionIfInvalid

__all__ = ["CounterCheckerInterface", "ThrowExceptionIfInvalid"]
