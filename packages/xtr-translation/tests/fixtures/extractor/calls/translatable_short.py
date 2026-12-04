# Read by the extractor tests, never imported or run: each message is built only to be found,
# so the checkers are told to let the results go unused. The tests read the line each message
# stands on, so this header keeps its length.
# pyright: reportUnusedCallResult=false
# ruff: noqa: INP001
from xtr_translation import t

t("translatable-short plain key")
t("""translatable-short triple-quoted key""")
t(r"translatable-short raw key")
t("translatable-short key with whitespace and escaped \t\\ sequences")
t(r"translatable-short raw key with whitespace and unescaped \n sequences")
t("""
translatable-short triple-quoted key
spanning lines
""")

t('translatable-short key with "quote mark at the end"')

t("translatable-short concatenated" + " message" + """ with triple quotes""")

t("translatable-short other-domain-test-no-params", {}, "not_messages")

t("translatable-short other-domain-test-params", {"foo": "bar"}, "not_messages")

t("translatable-short typecast", {"a": int("123")}, "not_messages")

t("translatable-short default domain", {}, None)

t(message="translatable-short named arguments", domain="not_messages")
