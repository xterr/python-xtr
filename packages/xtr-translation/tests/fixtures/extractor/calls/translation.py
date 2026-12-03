# type: ignore
# Read by the extractor tests, never imported or run: it calls a translator it never defines,
# so the checkers are told to let the undefined names be (above for ty, below for the others).
# pyright: reportUndefinedVariable=false, reportUnknownMemberType=false, reportUnusedCallResult=false
# ruff: noqa: F821, INP001, PGH003
translator.trans("plain key")
translator.trans("""triple-quoted key""")
translator.trans(r"raw key")
translator.trans("key with whitespace and escaped \t\\ sequences")
translator.trans(r"raw key with whitespace and unescaped \n sequences")
translator.trans("""
triple-quoted key
spanning lines
""")

translator.trans('key with "quote mark at the end"')

translator.trans("concatenated" + " message" + """ with triple quotes""" + r" and raw")
translator.trans(
    "implicitly concatenated message, the parts of which are long enough to stay on lines"
    " of their own"
)

translator.trans("other-domain-test-no-params", {}, "not_messages")

translator.trans("other-domain-test-params", {"foo": "bar"}, "not_messages")

translator.trans("other-domain-test-params-from-call", parameters_of(user), "not_messages")

translator.trans("typecast", {"a": int("123")}, "not_messages")

translator.trans("default domain", {}, None)

translator.trans(id="ordered-named-arguments", parameters={}, domain="not_messages")
translator.trans(domain="not_messages", id="disordered-named-arguments", parameters={})

translator.trans(key := "assignment-expressions-1", parameters := {}, domain := "not_messages")
translator.trans("assignment-expressions-2", parameters := {}, domain := "not_messages")
translator.trans("assignment-expressions-3", {}, domain := "not_messages")

translator.trans(
    domain=(domain := "not_messages"),
    id=(key := "assignment-expressions-in-named-arguments"),
    parameters=(parameters := {}),
)

translator.trans("mix-named-arguments", parameters={"foo": "bar"})
translator.trans("mix-named-arguments-locale", parameters={"foo": "bar"}, locale="de")
translator.trans("mix-named-arguments-without-domain", parameters={"foo": "bar"})
translator.trans("mix-named-arguments-without-parameters", domain="not_messages")
translator.trans("mix-named-arguments-disordered", domain="not_messages", parameters={})

translator.trans(*arguments)  # must not fail
translator.trans(**options)  # must not fail

OTHER_DOMAIN = "not_messages"
translator.trans("const-domain", {}, OTHER_DOMAIN)
