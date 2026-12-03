"""Loaders reading translations, from memory or from a file in one format, into a catalogue."""

from __future__ import annotations

from .array_loader import ArrayLoader
from .csv_file_loader import CsvFileLoader
from .file_loader import FileLoader
from .ini_file_loader import IniFileLoader
from .json_file_loader import JsonFileLoader
from .loader_interface import LoaderInterface
from .mo_file_loader import MoFileLoader
from .po_file_loader import PoFileLoader
from .qt_file_loader import QtFileLoader
from .xliff_file_loader import XliffFileLoader
from .yaml_file_loader import YamlFileLoader

__all__ = [
    "ArrayLoader",
    "CsvFileLoader",
    "FileLoader",
    "IniFileLoader",
    "JsonFileLoader",
    "LoaderInterface",
    "MoFileLoader",
    "PoFileLoader",
    "QtFileLoader",
    "XliffFileLoader",
    "YamlFileLoader",
]
