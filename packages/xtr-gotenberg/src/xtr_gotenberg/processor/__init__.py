"""What is made of a file Gotenberg answers with.

A :class:`ProcessorInterface` reads a generated file as it arrives and makes something of
it, so the file goes where it belongs without being held in memory first:

- :class:`NullProcessor` reads it and keeps nothing, which is what happens to a file no
  processor was named for;
- :class:`InMemoryProcessor` makes its bytes;
- :class:`TempfileProcessor` makes an open temporary file;
- :class:`FileProcessor` makes a file in a directory;
- :class:`StorageProcessor` makes a file in a storage of xtr-storage;
- :class:`ChainProcessor` hands the one file to several of them at once.

None of them leaves half a file behind when the file does not arrive whole.
"""

from __future__ import annotations

from .chain_processor import ChainProcessor
from .file_processor import FileProcessor
from .in_memory_processor import InMemoryProcessor
from .null_processor import NullProcessor
from .processor_interface import ProcessorInterface
from .storage_processor import StorageProcessor
from .tempfile_processor import TempfileProcessor

__all__ = [
    "ChainProcessor",
    "FileProcessor",
    "InMemoryProcessor",
    "NullProcessor",
    "ProcessorInterface",
    "StorageProcessor",
    "TempfileProcessor",
]
