"""Compiled templates kept on disk between runs.

Compiling a template is the costly part of loading it; the cache keeps the result so a
restarted application loads it instead. Its keys are salted with the environment's
configuration, so a changed option or engine version never loads code compiled for
another.
"""

from __future__ import annotations

from .environment_salt import environment_salt
from .salted_file_system_bytecode_cache import SaltedFileSystemBytecodeCache

__all__ = [
    "SaltedFileSystemBytecodeCache",
    "environment_salt",
]
