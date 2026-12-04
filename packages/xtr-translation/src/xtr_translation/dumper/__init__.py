"""Dumpers writing a catalogue out, one file per domain, in one format."""

from __future__ import annotations

from .csv_file_dumper import CsvFileDumper
from .dumper_interface import DumperInterface
from .file_dumper import FileDumper
from .ini_file_dumper import IniFileDumper
from .json_file_dumper import JsonFileDumper
from .mo_file_dumper import MoFileDumper
from .po_file_dumper import PoFileDumper
from .qt_file_dumper import QtFileDumper
from .xliff_file_dumper import XliffFileDumper
from .yaml_file_dumper import YamlFileDumper

__all__ = [
    "CsvFileDumper",
    "DumperInterface",
    "FileDumper",
    "IniFileDumper",
    "JsonFileDumper",
    "MoFileDumper",
    "PoFileDumper",
    "QtFileDumper",
    "XliffFileDumper",
    "YamlFileDumper",
]
