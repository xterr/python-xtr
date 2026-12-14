from __future__ import annotations

from dataclasses import dataclass
from typing import final

import jinja2
import pytest
from xtr_serializer import JsonEncoder, PydanticNormalizer, Serializer

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension.serializer_extension import SerializerExtension

pytestmark = pytest.mark.anyio


@final
@dataclass(frozen=True, slots=True)
class _Book:
    title: str
    pages: int


def _extension() -> SerializerExtension:
    serializer = Serializer([PydanticNormalizer()], [JsonEncoder()])
    return SerializerExtension(serializer, serializer)


def test_a_value_is_serialized_as_json_by_default() -> None:
    assert _extension().serialize(_Book("Dune", 412)) == '{"title":"Dune","pages":412}'


def test_the_context_reaches_the_serializer() -> None:
    serialized = _extension().serialize(_Book("Dune", 412), "json", {"json_indent": 1})

    assert serialized == '{\n "title": "Dune",\n "pages": 412\n}'


def test_a_value_is_normalized_into_plain_data() -> None:
    assert _extension().normalize(_Book("Dune", 412)) == {"title": "Dune", "pages": 412}


def test_it_adds_the_serialize_and_normalize_filters() -> None:
    assert sorted(_extension().get_filters()) == ["normalize", "serialize"]


async def test_a_template_writes_a_value_serialized_and_escaped() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [_extension()], {}
    )

    rendered = await environment.from_string(
        "{{ book|serialize }} {{ (book|normalize).title }}"
    ).render_async(book=_Book("<Dune>", 412))

    assert rendered == "{&#34;title&#34;:&#34;&lt;Dune&gt;&#34;,&#34;pages&#34;:412} &lt;Dune&gt;"
