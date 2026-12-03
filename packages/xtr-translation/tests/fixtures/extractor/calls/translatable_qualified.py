# type: ignore
# Read by the extractor tests, never imported or run, so the checkers are told to let what it
# names be (above for ty, below for the others), whether or not it exists where it is imported.
# pyright: reportAttributeAccessIssue=false, reportMissingImports=false
# pyright: reportUnknownMemberType=false, reportUnusedCallResult=false
# ruff: noqa: INP001, PGH003
import xtr_translation.translatable_message

import xtr_translation
import xtr_translation as translation

xtr_translation.TranslatableMessage("translatable-qualified plain key")
xtr_translation.TranslatableMessage("""translatable-qualified triple-quoted key""")
xtr_translation.TranslatableMessage(
    "translatable-qualified concatenated" + " message" + """ with triple quotes"""
)

xtr_translation.TranslatableMessage(
    "translatable-qualified other-domain-test-params", {"foo": "bar"}, "not_messages"
)

xtr_translation.TranslatableMessage("translatable-qualified default domain", {}, None)

translation.TranslatableMessage("translatable-qualified through an alias")
xtr_translation.translatable_message.TranslatableMessage("translatable-qualified by its module")
