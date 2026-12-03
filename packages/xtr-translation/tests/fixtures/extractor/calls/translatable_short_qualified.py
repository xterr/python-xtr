# type: ignore
# Read by the extractor tests, never imported or run, so the checkers are told to let what it
# names be (above for ty, below for the others), whether or not it exists where it is imported.
# pyright: reportAttributeAccessIssue=false, reportUnknownMemberType=false, reportUnusedCallResult=false
# ruff: noqa: INP001, PGH003
import xtr_translation

xtr_translation.t("translatable-short-qualified plain key")
xtr_translation.t("""translatable-short-qualified triple-quoted key""")
xtr_translation.t("translatable-short-qualified concatenated" + " message")

xtr_translation.t("translatable-short-qualified other-domain-test-params", {"a": 1}, "not_messages")

xtr_translation.t("translatable-short-qualified default domain", {}, None)
