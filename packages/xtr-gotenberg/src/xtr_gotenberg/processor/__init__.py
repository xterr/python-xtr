"""What is made of a file Gotenberg answers with.

A :class:`ProcessorInterface` reads a generated file as it arrives and makes something of
it, so the file goes where it belongs without being held in memory first.
"""

from __future__ import annotations

from .processor_interface import ProcessorInterface

__all__ = ["ProcessorInterface"]
