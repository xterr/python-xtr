"""Operations comparing two catalogues: what is new, what is obsolete, and what remains."""

from __future__ import annotations

from .abstract_operation import AbstractOperation, Batch
from .merge_operation import MergeOperation
from .operation_interface import OperationInterface
from .target_operation import TargetOperation

__all__ = [
    "AbstractOperation",
    "Batch",
    "MergeOperation",
    "OperationInterface",
    "TargetOperation",
]
