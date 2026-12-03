# type: ignore
# Read by the extractor tests, never imported or run: it calls a translator it never defines,
# so the checkers are told to let the undefined names be (above for ty, below for the others).
# pyright: reportUndefinedVariable=false, reportUnknownMemberType=false, reportUnusedCallResult=false
# pyright: reportArgumentType=false, reportUnknownArgumentType=false
# ruff: noqa: F541, F821, INP001, PGH003, UP031, UP032
# Ids computed when the code runs: none of them is a message the extractor can know.
translator.trans(f"f-string with {placeholder}")
translator.trans(f"f-string without placeholders")
translator.trans(f"f-string concatenated" + " message")
translator.trans(key)
translator.trans("concatenated with " + key)
translator.trans("formatted %s" % key)
translator.trans("formatted {}".format(key))
translator.trans(b"bytes key")
translator.trans(123)
translator.trans("")
translator.trans(*keys, "keys from an unpacked sequence")
t(message)
t(message=key)
translator.trans("unresolved domain", {}, domain_of(user))
