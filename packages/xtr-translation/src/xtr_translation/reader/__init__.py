"""Reading the translation files kept under a directory into a catalogue."""

from __future__ import annotations

from .translation_reader import TranslationReader
from .translation_reader_interface import TranslationReaderInterface

__all__ = ["TranslationReader", "TranslationReaderInterface"]
