# type: ignore
# Read by the extractor tests, never imported or run, so the checkers are told to let what it
# names be (above for ty, below for the others), whether or not it exists where it is imported.
# pyright: reportAttributeAccessIssue=false, reportMissingImports=false, reportUnknownMemberType=false
# pyright: reportUnknownVariableType=false, reportUnusedCallResult=false
# ruff: noqa: INP001, PGH003
import app.model
import translatable_message

from xtr_translation import TranslatableMessage

app.model.TranslatableMessage("message from an unrelated class")
translatable_message.Message("message from an unrelated module")
TranslatableMessage("message from the library class")
