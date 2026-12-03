# type: ignore
# Read by the extractor tests, never imported or run, so the checkers are told to let what it
# names be (above for ty, below for the others), whether or not it exists where it is imported.
# pyright: reportMissingImports=false, reportUnknownVariableType=false, reportUnusedCallResult=false
# ruff: noqa: INP001, PGH003
from app.model import TranslatableMessage

from .model import TranslatableMessage as RelativeMessage

TranslatableMessage("message from a class imported from elsewhere")
RelativeMessage("message from a class imported relatively")
