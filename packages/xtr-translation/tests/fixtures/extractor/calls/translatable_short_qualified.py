# Read by the extractor tests, never imported or run: each message is built only to be found,
# so the checkers are told to let the results go unused. The tests read the line each message
# stands on, so this header keeps its length.
# pyright: reportUnusedCallResult=false
# ruff: noqa: INP001
import xtr_translation

xtr_translation.t("translatable-short-qualified plain key")
xtr_translation.t("""translatable-short-qualified triple-quoted key""")
xtr_translation.t("translatable-short-qualified concatenated" + " message")

xtr_translation.t("translatable-short-qualified other-domain-test-params", {"a": 1}, "not_messages")

xtr_translation.t("translatable-short-qualified default domain", {}, None)
