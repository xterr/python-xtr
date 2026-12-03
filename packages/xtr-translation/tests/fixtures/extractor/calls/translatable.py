# Read by the extractor tests, never imported or run: each message is built only to be found,
# so the checkers are told to let the results go unused. The tests read the line each message
# stands on, so this header keeps its length.
# pyright: reportUnusedCallResult=false
# ruff: noqa: INP001
from xtr_translation import TranslatableMessage

TranslatableMessage("translatable plain key")
TranslatableMessage("""translatable triple-quoted key""")
TranslatableMessage(r"translatable raw key")
TranslatableMessage("translatable key with whitespace and escaped \t\\ sequences")
TranslatableMessage(r"translatable raw key with whitespace and unescaped \n sequences")
TranslatableMessage("""
translatable triple-quoted key
spanning lines
""")

TranslatableMessage('translatable key with "quote mark at the end"')

TranslatableMessage("translatable concatenated" + " message" + """ with triple quotes""")

TranslatableMessage("translatable other-domain-test-no-params", {}, "not_messages")

TranslatableMessage("translatable other-domain-test-params", {"foo": "bar"}, "not_messages")

TranslatableMessage("translatable typecast", {"a": int("123")}, "not_messages")

TranslatableMessage("translatable default domain", {}, None)

TranslatableMessage(message="translatable named arguments", domain="not_messages")
TranslatableMessage("translatable mix-named-arguments", domain="not_messages")
