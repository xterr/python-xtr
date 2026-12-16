from __future__ import annotations

from xtr_gotenberg.builder import ConfigurationNode


def _setter(builder: object, landscape: bool) -> object:
    return builder, landscape


def test_it_holds_the_option_s_name_setter_and_type() -> None:
    node = ConfigurationNode("landscape", _setter, bool)

    assert (node.name, node.setter, node.value_type) == ("landscape", _setter, bool)


def test_it_takes_one_value_unless_told_otherwise() -> None:
    assert ConfigurationNode("landscape", _setter, bool).variadic is False


def test_two_nodes_holding_the_same_are_equal() -> None:
    assert ConfigurationNode("files", _setter, str, variadic=True) == ConfigurationNode(
        "files", _setter, str, variadic=True
    )
