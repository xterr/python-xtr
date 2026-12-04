# Read by the extractor tests, never imported or run: each message is built only to be found,
# so the checkers are told to let the results go unused. The tests read the line each message
# stands on, so this header keeps its length; the imports name the class every way the
# extractor must recognise it: through the package, through an alias of it, and through the
# module the class is defined in.
# pyright: reportUnusedCallResult=false
# ruff: noqa: INP001
import xtr_translation
import xtr_translation as translation
import xtr_translation.translatable_message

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
