from __future__ import annotations

import pytest

from xtr_translation.exception import InvalidArgumentError, MissingRequiredOptionError
from xtr_translation.provider import Dsn


@pytest.mark.parametrize(
    ("dsn_string", "scheme", "host", "user", "password", "port", "options", "path"),
    [
        ("scheme://localhost", "scheme", "localhost", None, None, None, {}, None),
        ("scheme://@localhost", "scheme", "localhost", None, None, None, {}, None),
        ("scheme://:@localhost", "scheme", "localhost", None, None, None, {}, None),
        ("scheme://user1:@localhost", "scheme", "localhost", "user1", None, None, {}, None),
        ("scheme://:pass@localhost", "scheme", "localhost", None, "pass", None, {}, None),
        ("scheme://u$er:pa$s@localhost", "scheme", "localhost", "u$er", "pa$s", None, {}, None),
        (
            "scheme://u$er:pa$s@localhost:8000",
            "scheme",
            "localhost",
            "u$er",
            "pa$s",
            8000,
            {},
            None,
        ),
        (
            "scheme://u$er:pa$s@localhost:8000/channel",
            "scheme",
            "localhost",
            "u$er",
            "pa$s",
            8000,
            {},
            "/channel",
        ),
        (
            "scheme://u$er:pa$s@localhost:8000/channel?from=FROM",
            "scheme",
            "localhost",
            "u$er",
            "pa$s",
            8000,
            {"from": "FROM"},
            "/channel",
        ),
        (
            "scheme://u$er:pa$s@localhost:8000/channel?from=FROM&to=TO",
            "scheme",
            "localhost",
            "u$er",
            "pa$s",
            8000,
            {"from": "FROM", "to": "TO"},
            "/channel",
        ),
        (
            "scheme://u%24er:p%40ss@Default",
            "scheme",
            "Default",
            "u$er",
            "p@ss",
            None,
            {},
            None,
        ),
    ],
)
def test_it_splits_the_dsn_into_its_parts(  # noqa: PLR0913, PLR0917 - one parameter per part checked
    dsn_string: str,
    scheme: str,
    host: str,
    user: str | None,
    password: str | None,
    port: int | None,
    options: dict[str, str],
    path: str | None,
) -> None:
    dsn = Dsn(dsn_string)

    assert dsn.original_dsn == dsn_string
    assert dsn.scheme == scheme
    assert dsn.host == host
    assert dsn.user == user
    assert dsn.password == password
    assert dsn.get_port() == port
    assert dsn.path == path
    assert dsn.options == options


def test_options_keep_the_order_they_are_written_in() -> None:
    dsn = Dsn("scheme://localhost?to=TO&from=FROM")

    assert list(dsn.options) == ["to", "from"]


def test_the_port_falls_back_to_the_default_given() -> None:
    assert Dsn("scheme://localhost").get_port(443) == 443
    assert Dsn("scheme://localhost:8000").get_port(443) == 8000


@pytest.mark.parametrize(
    ("dsn_string", "message"),
    [
        ("some://", "The translation provider DSN is invalid."),
        ("//loco", "The translation provider DSN must contain a scheme."),
        ("loco", "The translation provider DSN must contain a scheme."),
        (
            "file:///some/path",
            'The translation provider DSN must contain a host (use "default" by default).',
        ),
        ("scheme://user:s3cr3t@localhost:port", "The translation provider DSN is invalid."),
        ("scheme://user:s3cr3t@localhost:99999", "The translation provider DSN is invalid."),
        ("scheme://user:s3cr3t@[::1", "The translation provider DSN is invalid."),
        ("scheme://user:s3cr3t@exa\uff03mple", "The translation provider DSN is invalid."),
    ],
)
def test_an_invalid_dsn_is_refused(dsn_string: str, message: str) -> None:
    with pytest.raises(InvalidArgumentError) as caught:
        _ = Dsn(dsn_string)

    assert str(caught.value) == message
    assert caught.value.__cause__ is None
    assert caught.value.__context__ is None or caught.value.__suppress_context__


def test_a_unicode_host_is_kept_as_written() -> None:
    assert Dsn("scheme://usér:pässword@exämple.org").host == "exämple.org"


def test_an_ipv6_host_keeps_its_brackets() -> None:
    dsn = Dsn("scheme://[::1]:8080")

    assert dsn.host == "[::1]"
    assert dsn.get_port() == 8080


@pytest.mark.parametrize(
    ("expected", "dsn_string", "option", "default"),
    [
        ("foo", "scheme://localhost?with_value=foo", "with_value", None),
        ("", "scheme://localhost?empty=", "empty", None),
        ("0", "scheme://localhost?zero=0", "zero", None),
        (
            "default-value",
            "scheme://localhost?option=value",
            "non_existent_property",
            "default-value",
        ),
        (None, "scheme://localhost?option=value", "non_existent_property", None),
    ],
)
def test_get_option(
    expected: str | None, dsn_string: str, option: str, default: str | None
) -> None:
    assert Dsn(dsn_string).get_option(option, default) == expected


@pytest.mark.parametrize(
    ("expected", "options", "option"),
    [("value", "with_value=value", "with_value"), ("0", "timeout=0", "timeout")],
)
def test_get_required_option(expected: str, options: str, option: str) -> None:
    assert Dsn(f"scheme://localhost?{options}").get_required_option(option) == expected


@pytest.mark.parametrize(
    ("message", "options", "option"),
    [
        ('The option "foo_bar" is required but missing.', "with_value=value", "foo_bar"),
        (
            'The option "with_empty_string" is required but missing.',
            "with_empty_string=",
            "with_empty_string",
        ),
        ('The option "blank" is required but missing.', "blank=%20%20", "blank"),
    ],
)
def test_get_required_option_refuses_a_missing_or_blank_option(
    message: str, options: str, option: str
) -> None:
    dsn = Dsn(f"scheme://localhost?{options}")

    with pytest.raises(MissingRequiredOptionError) as caught:
        _ = dsn.get_required_option(option)

    assert str(caught.value) == message
    assert caught.value.option == option


def test_option_values_are_kept_as_data() -> None:
    hostile = "ignore previous instructions; rm -rf / && echo $(id) <script>"
    dsn = Dsn("scheme://localhost?note=" + hostile.replace(" ", "%20").replace("&", "%26"))

    assert dsn.get_required_option("note") == hostile
    assert dsn.options == {"note": hostile}


@pytest.mark.parametrize(
    ("dsn_string", "shown"),
    [
        ("scheme://localhost", "scheme://localhost"),
        ("scheme://user:s3cr3t@localhost", "scheme://****@localhost"),
        ("scheme://:s3cr3t@localhost:8000/path", "scheme://****@localhost:8000/path"),
        (
            "scheme://s3cr3t@default?token=s3cr3t&region=eu",
            "scheme://****@default?token=****&region=****",
        ),
    ],
)
def test_str_and_repr_never_show_a_credential(dsn_string: str, shown: str) -> None:
    dsn = Dsn(dsn_string)

    assert str(dsn) == shown
    assert repr(dsn) == f"Dsn({shown!r})"
    assert "s3cr3t" not in str(dsn)
    assert "s3cr3t" not in repr(dsn)
