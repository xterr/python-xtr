"""The pseudo-localization translator: accents, expansion, brackets and HTML kept intact."""

from __future__ import annotations

import math
import re
from random import Random
from typing import TYPE_CHECKING, TypedDict, Unpack, final

import pytest
from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface

from xtr_translation.exception import InvalidArgumentError, LogicError
from xtr_translation.identity_translator import IdentityTranslator
from xtr_translation.loader import ArrayLoader
from xtr_translation.pseudo_localization_translator import PseudoLocalizationTranslator
from xtr_translation.translator import Translator
from xtr_translation.translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from collections.abc import Sequence


class _Options(TypedDict, total=False):
    accents: bool
    expansion_factor: float
    brackets: bool
    parse_html: bool
    localizable_html_attributes: Sequence[str]


def _isolated(**options: Unpack[_Options]) -> _Options:
    """Every option off but the ones given, so each case shows one option's effect."""
    isolated: _Options = {
        "accents": False,
        "expansion_factor": 1.0,
        "brackets": False,
        "parse_html": False,
        "localizable_html_attributes": (),
    }
    isolated.update(options)
    return isolated


def _pseudo(message: str, options: _Options, seed: int = 987) -> str:
    # Seeded so the padding drawn is the same on every run; nothing here is secret.
    generator = Random(seed)  # noqa: S311 — padding, not security.
    translator = PseudoLocalizationTranslator(
        IdentityTranslator(), random_generator=generator, **options
    )
    return translator.trans(message)


_DIV = '<div data-label="fcy"><a href="#" title="bar" data-content="ccc">foo</a></div>'
_DIV_ACCENTED_TEXT = (
    '<div data-label="fcyéé"><a href="#" title="bar" data-content="ccc">ƒöö éé</a></div>'
)


@pytest.mark.parametrize(
    ("expected", "message", "options"),
    [
        ("[ƒöö⭐ ≤þ≥ƁÅŔ≤⁄þ≥]", "foo⭐ <p>BAR</p>", _Options()),
        (f"before {_DIV} after", f"before {_DIV} after", _isolated(parse_html=True)),
        (
            f"ƀéƒöŕé {_DIV_ACCENTED_TEXT} åƒţéŕ",
            (
                'before <div data-label="fcyéé"><a href="#" title="bar" data-content="ccc">foo éé'
                "</a></div> after"
            ),
            _isolated(parse_html=True, accents=True),
        ),
        (
            (
                'ƀéƒöŕé <div data-label="ƒçý"><a href="#" title="ƀåŕ" data-content="ccc">ƒöö</a>'
                "</div> åƒţéŕ"
            ),
            f"before {_DIV} after",
            _isolated(
                parse_html=True, localizable_html_attributes=("data-label", "title"), accents=True
            ),
        ),
        (
            (
                " ¡″♯€‰⅋´{}⁎⁺،‐·⁄⓪①②③④⑤⑥⑦⑧⑨∶⁏≤≂≥¿՞ÅƁÇÐÉƑĜĤÎĴĶĻṀÑÖÞǪŔŠŢÛṼŴẊÝŽ⁅∖⁆"
                "˄‿‵åƀçðéƒĝĥîĵķļɱñöþǫŕšţûṽŵẋýž(¦)˞"
            ),
            (
                " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`"
                "abcdefghijklmnopqrstuvwxyz{|}~"
            ),
            _isolated(accents=True),
        ),
        # Only the visible text is measured, so the tags add no expansion.
        (
            "foo <p>bar</p> ~~~ ~~",
            "foo <p>bar</p>",
            _isolated(parse_html=True, expansion_factor=2.0),
        ),
        # 6 * 1.35 is 8.1, rounded up to 9.
        ("foobar ~~", "foobar", _isolated(expansion_factor=1.35)),
        ("[foobar]", "foobar", _isolated(brackets=True)),
        # The brackets alone already bring it to the length asked for.
        ("[ab]", "ab", _isolated(expansion_factor=2.0, brackets=True)),
        # The brackets count towards the expansion.
        ("[foobar ~~~]", "foobar", _isolated(expansion_factor=2.0, brackets=True)),
        (
            '<p data-foo="&quot;ççç&lt;å">ƀåŕ</p>',
            '<p data-foo="&quot;ccc&lt;a">bar</p>',
            _isolated(parse_html=True, localizable_html_attributes=("data-foo",), accents=True),
        ),
        (
            '<p data-foo="ççéç&quot;&quot;">ƀåéŕ</p>',
            '<p data-foo="ccéc&quot;&quot;">baér</p>',
            _isolated(parse_html=True, localizable_html_attributes=("data-foo",), accents=True),
        ),
        (
            '<p data-foo="ccc&quot;&quot;">ƀåŕ</p>',
            '<p data-foo="ccc&quot;&quot;">bar</p>',
            _isolated(parse_html=True, accents=True),
        ),
        ("<p>″≤″</p>", "<p>&quot;&lt;&quot;</p>", _isolated(parse_html=True, accents=True)),
        ("<p>👇👇👇👇👇👇👇</p>", "<p>👇👇👇👇👇👇👇</p>", _isolated(parse_html=True)),
    ],
)
def test_trans(expected: str, message: str, options: _Options) -> None:
    assert _pseudo(message, options) == expected


def test_expansion_pads_with_runs_as_long_as_the_words_drawn() -> None:
    # Which word length is drawn depends on the generator: this seed draws the longer one.
    assert (
        _pseudo("foo <p>bar</p>", _isolated(expansion_factor=2.0), seed=0)
        == "foo <p>bar</p> ~~~~~~~~~~ ~~"
    )


def test_expansion_of_a_long_text_doubles_its_length_with_word_shaped_runs() -> None:
    message = "Pseudo text is a quick, honest way to find strings nobody sent to translators."

    translated = _pseudo(message, _isolated(expansion_factor=2.0))

    assert translated.startswith(message + " ")
    assert len(translated) == math.ceil(len(message) * 2.0)
    word_lengths = {len(word) for word in message.split(" ")}
    runs = translated[len(message) + 1 :].split(" ")
    assert all(re.fullmatch("~+", run) for run in runs)
    assert all(len(run) in word_lengths for run in runs[:-1])


@pytest.mark.parametrize("expansion_factor", [0, 0.99, -1])
def test_an_expansion_factor_below_one_is_refused(expansion_factor: float) -> None:
    with pytest.raises(
        InvalidArgumentError, match=r"The expansion factor must be greater than or equal to 1\."
    ):
        _ = PseudoLocalizationTranslator(IdentityTranslator(), expansion_factor=expansion_factor)


def test_without_accents_or_expansion_html_is_left_unparsed() -> None:
    message = "foo <div>bar"

    assert _pseudo(message, _isolated(parse_html=True)) == message


@pytest.mark.parametrize(
    ("expected", "message"),
    [
        # An element left open is closed at the end, as a browser would read it.
        ("ƒöö <div>ƀåŕ</div>", "foo <div>bar"),
        # A closing tag nothing opened is dropped.
        ("ƒöö ƀåŕ", "foo </span>bar"),
        # Script and style bodies are code, not text: left as they are.
        (
            '<script>if (a < b) { alert("x"); }</script>ţ',
            '<script>if (a < b) { alert("x"); }</script>t',
        ),
        ("<style>p > a { color: red }</style>", "<style>p > a { color: red }</style>"),
        ("<!-- keep me -->ţ", "<!-- keep me -->t"),
        ("<![CDATA[x < y]]>ţ", "<![CDATA[x < y]]>t"),
        ("<!DOCTYPE html><p>ĥî</p>", "<!DOCTYPE html><p>hi</p>"),
        ("<?xml version='1.0'?>ĥî", "<?xml version='1.0'?>hi"),
        ("⅋ ≤ ″ ⓪", "&amp; &lt; &quot; &#48;"),
        ('ƀ<br>å<img src="x.png" alt="">ŕ', 'b<br>a<img src="x.png" alt="">r'),
        ("<br>ƀ", "<br/>b"),
        ("<div></div>å", "<div/>a"),
        ('<input disabled="">', "<input disabled>"),
        # The first of two same-named attributes wins.
        ('<a href="1">ẋ</a>', '<a href="1" href="2">x</a>'),
        ('<a href="#"></a>', "<A HREF='#'>"),
    ],
)
def test_malformed_html_is_read_without_losing_its_tags(expected: str, message: str) -> None:
    assert _pseudo(message, _isolated(parse_html=True, accents=True)) == expected


def test_text_markup_characters_stay_escaped_when_not_accented() -> None:
    translated = _pseudo("<p>&lt;b&gt; &amp;</p>", _isolated(parse_html=True, expansion_factor=1.5))

    assert translated.startswith("<p>&lt;b&gt; &amp;</p>")


def test_a_very_long_message_is_translated_in_full() -> None:
    message = "<p>" + "word " * 20_000 + "</p>"

    translated = _pseudo(message, _isolated(parse_html=True, accents=True, expansion_factor=1.5))

    assert translated.startswith("<p>" + "ŵöŕð " * 20_000 + "</p>")
    # Half the visible length again, drawn as runs of four tildes.
    assert len(translated) == len(message) + 50_000


def test_catalogues_come_from_a_wrapped_translator_bag() -> None:
    inner = Translator("en")
    inner.add_loader("array", ArrayLoader())
    inner.add_resource("array", {"foo": "bar"}, "en")
    translator = PseudoLocalizationTranslator(inner)

    assert translator.get_catalogue("en") is inner.get_catalogue("en")
    assert translator.get_catalogues() == inner.get_catalogues()
    assert translator.trans("foo") == "[ƀåŕ]"


def test_catalogues_are_refused_when_the_wrapped_translator_holds_none() -> None:
    translator = PseudoLocalizationTranslator(IdentityTranslator())

    with pytest.raises(LogicError, match="IdentityTranslator"):
        _ = translator.get_catalogue()
    with pytest.raises(LogicError, match="IdentityTranslator"):
        _ = translator.get_catalogues()


def test_the_locale_is_the_wrapped_translators() -> None:
    inner = IdentityTranslator()
    translator = PseudoLocalizationTranslator(inner)

    translator.set_locale("fr")

    assert translator.get_locale() == inner.get_locale() == "fr"


def test_setting_the_locale_is_refused_when_the_wrapped_translator_cannot_follow_one() -> None:
    translator = PseudoLocalizationTranslator(_Fixed())

    with pytest.raises(LogicError, match="_Fixed"):
        translator.set_locale("fr")


def test_it_is_a_locale_aware_translator_bag() -> None:
    translator = PseudoLocalizationTranslator(IdentityTranslator())

    assert isinstance(translator, TranslatorInterface)
    assert isinstance(translator, TranslatorBagInterface)
    assert isinstance(translator, LocaleAwareInterface)


@final
class _Fixed:
    """A translator with a locale nobody can change."""

    def trans(
        self,
        id: str,  # noqa: A002 — the interface's own name.
        parameters: object = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        del parameters, domain, locale
        return id

    def get_locale(self) -> str:
        return "en"
