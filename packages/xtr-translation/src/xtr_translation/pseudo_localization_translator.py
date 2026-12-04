"""A translator that disguises translations, to show what is left untranslated."""

from __future__ import annotations

import math
import re
from html.parser import HTMLParser
from itertools import accumulate
from random import Random
from typing import TYPE_CHECKING, Final, final, override

from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface

from .exception import InvalidArgumentError, LogicError
from .translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping, Sequence

    from .message_catalogue_interface import MessageCatalogueInterface

__all__ = ["PseudoLocalizationTranslator"]

type _Part = tuple[bool, bool, str]
"""A piece of the translation: whether it is visible, whether it may change, and its text."""

_EXPANSION_CHARACTER: Final = "~"

_ACCENTS: Final = str.maketrans(
    "!\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_`abcdefghijklmnopqrstuvwxyz{|}~",
    "¡″♯€‰⅋´{}⁎⁺،‐·⁄⓪①②③④⑤⑥⑦⑧⑨∶⁏≤≂≥¿՞ÅƁÇÐÉƑĜĤÎĴĶĻṀÑÖÞǪŔŠŢÛṼŴẊÝŽ⁅∖⁆˄‿‵åƀçðéƒĝĥîĵķļɱñöþǫŕšţûṽŵẋýž(¦)˞",
)

_ATTRIBUTE_ESCAPES: Final = str.maketrans(
    {
        "&": "&amp;",
        '"': "&quot;",
        "'": "&#039;",
        "<": "&lt;",
        ">": "&gt;",
    }
)
_TEXT_ESCAPES: Final = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;"})
_ENTITY: Final = re.compile(r"(&(?:amp|quot|#039|lt|gt);+)")
_SPACES: Final = re.compile(r" +")

# Elements that never hold anything, so never take a closing tag.
_VOID_ELEMENTS: Final = frozenset({
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
})  # fmt: skip
# Elements whose body is code rather than text.
_RAW_TEXT_ELEMENTS: Final = frozenset({"script", "style"})


@final
class PseudoLocalizationTranslator(
    TranslatorInterface, TranslatorBagInterface, LocaleAwareInterface
):
    """Translates through another translator, then makes the result look foreign.

    Meant for development: a page rendered through it shows at a glance which texts went
    through the translator — they come out accented, padded and bracketed — and which were
    written straight into the page. The padding shows where a longer language would break
    the layout; the brackets show where a text gets cut off.
    """

    __slots__ = (
        "_accents",
        "_brackets",
        "_expansion_factor",
        "_localizable_html_attributes",
        "_parse_html",
        "_random",
        "_translator",
    )

    def __init__(  # noqa: PLR0913 — each option is a knob of its own, all keyword-only.
        self,
        translator: TranslatorInterface,
        *,
        accents: bool = True,
        expansion_factor: float = 1.0,
        brackets: bool = True,
        parse_html: bool = False,
        localizable_html_attributes: Sequence[str] = (),
        random_generator: Random | None = None,
    ) -> None:
        """Wrap ``translator``.

        Args:
            translator: Produces the translations to disguise.
            accents: Replace each printable ASCII character with a look-alike (``foo`` reads
                ``ƒöö``).
            expansion_factor: Pad the translation with runs of ``~`` until it is this many
                times as long as it was (2 turns ``foo`` into ``foo ~~``).
            brackets: Wrap the translation in square brackets.
            parse_html: Read the translation as HTML, so tags and entities are left alone and
                only the visible text is measured. Ignored when neither accents nor expansion
                would change anything. Elements left open are closed and stray closing tags
                dropped, as a browser would read them.
            localizable_html_attributes: The attributes whose values are accented too, when
                ``parse_html`` is on — ``title``, say.
            random_generator: Draws the length of each padding run among the translation's
                word lengths. Defaults to a new, unseeded generator.

        Raises:
            InvalidArgumentError: ``expansion_factor`` is below 1.
        """
        if expansion_factor < 1.0:
            raise InvalidArgumentError("The expansion factor must be greater than or equal to 1.")
        self._translator = translator
        self._accents = accents
        self._expansion_factor = expansion_factor
        self._brackets = brackets
        self._parse_html = parse_html and (accents or expansion_factor != 1.0)
        self._localizable_html_attributes = frozenset(localizable_html_attributes)
        # Padding only has to look like text, not be unpredictable.
        self._random = Random() if random_generator is None else random_generator  # noqa: S311

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        translated: list[str] = []
        visible: list[str] = []
        for is_visible, is_localizable, text in self._parts(
            self._translator.trans(id, parameters, domain, locale)
        ):
            if is_visible:
                visible.append(text)
            translated.append(self._accented(text) if is_localizable else text)
        translated.append(self._expansion("".join(visible)))
        joined = "".join(translated)
        return f"[{joined}]" if self._brackets else joined

    @override
    def set_locale(self, locale: str) -> None:
        if not isinstance(self._translator, LocaleAwareInterface):
            name = type(self._translator).__name__
            raise LogicError(
                f'The locale cannot be set: the wrapped translator "{name}" does not follow one.'
            )
        self._translator.set_locale(locale)

    @override
    def get_locale(self) -> str:
        return self._translator.get_locale()

    @override
    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        return self._bag().get_catalogue(locale)

    @override
    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return self._bag().get_catalogues()

    def _bag(self) -> TranslatorBagInterface:
        """Return the wrapped translator as the holder of catalogues it must be."""
        if not isinstance(self._translator, TranslatorBagInterface):
            name = type(self._translator).__name__
            raise LogicError(
                f'The catalogues cannot be read: the wrapped translator "{name}" holds none.'
            )
        return self._translator

    def _parts(self, translated: str) -> list[_Part]:
        """Split ``translated`` into the pieces to keep and the pieces to disguise."""
        if not self._parse_html:
            return [(True, True, translated)]
        parser = _HtmlTree()
        parser.feed(translated)
        parser.close()
        return list(self._node_parts(parser.root.children))

    def _node_parts(self, children: Iterable[_Element | _Raw | str]) -> Iterable[_Part]:
        """Yield the pieces of ``children``, tags and attributes kept as they are."""
        for child in children:
            match child:
                case str():
                    yield (True, True, child)
                case _Raw(text=text):
                    yield (False, False, text)
                case _Element(tag=tag, attributes=attributes, children=grandchildren):
                    yield (False, False, f"<{tag}")
                    for name, value in attributes.items():
                        yield (False, False, f' {name}="')
                        localizable = name in self._localizable_html_attributes
                        escaped = value.translate(_ATTRIBUTE_ESCAPES)
                        for index, piece in enumerate(_ENTITY.split(escaped)):
                            if piece:
                                yield (False, localizable and index % 2 == 0, piece)
                        yield (False, False, '"')
                    yield (False, False, ">")
                    yield from self._node_parts(grandchildren)
                    if tag not in _VOID_ELEMENTS:
                        yield (False, False, f"</{tag}>")

    def _accented(self, text: str) -> str:
        """Return ``text`` with look-alike characters, and safe to write back as HTML."""
        accented = text.translate(_ACCENTS) if self._accents else text
        return accented.translate(_TEXT_ESCAPES) if self._parse_html else accented

    def _expansion(self, visible: str) -> str:
        """Return the padding that brings ``visible`` to the expansion factor's length.

        The padding is made of runs of ``~`` as long as words of the text, drawn at random in
        proportion to how often each length occurs, so it wraps like the text would.
        """
        if self._expansion_factor <= 1.0:
            return ""
        missing = math.ceil(len(visible) * self._expansion_factor) - len(visible)
        if self._brackets:
            missing -= 2
        if missing <= 0:
            return ""
        counts: dict[int, int] = {}
        for word in _SPACES.split(visible):
            if word and len(word) < missing:
                counts[len(word)] = counts.get(len(word), 0) + 1
        # The most frequent lengths first; the draw walks them in this order.
        lengths = dict(sorted(counts.items(), key=lambda item: -item[1]))
        total = sum(lengths.values())
        padding: list[str] = []
        while lengths:
            draw = self._random.randint(1, total)
            length = next(
                length
                for length, reached in zip(lengths, accumulate(lengths.values()), strict=True)
                if reached >= draw
            )
            padding.append(" " + _EXPANSION_CHARACTER * length)
            missing -= length + 1
            if missing == 0:
                return "".join(padding)
            while lengths and max(lengths) >= missing:
                total -= lengths.pop(max(lengths))
        padding.append(_filler(missing))
        return "".join(padding)


def _filler(missing: int) -> str:
    """Return ``missing`` characters of padding, as one run."""
    return _EXPANSION_CHARACTER if missing == 1 else " " + _EXPANSION_CHARACTER * (missing - 1)


@final
class _Raw:
    """Markup passed through untouched: a comment, a declaration, a script's body."""

    __slots__ = ("text",)
    __match_args__ = ("text",)

    def __init__(self, text: str) -> None:
        self.text = text


@final
class _Element:
    """An HTML element, with its attributes — the first of each name — and its children."""

    __slots__ = ("attributes", "children", "tag")

    def __init__(self, tag: str, attributes: dict[str, str]) -> None:
        self.tag = tag
        self.attributes = attributes
        self.children: list[_Element | _Raw | str] = []


@final
class _HtmlTree(HTMLParser):
    """Builds the element tree of an HTML fragment, mending what a browser would mend."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = _Element("", {})
        self._open: list[_Element] = [self.root]

    @override
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        element = self._append(tag, attrs)
        if tag not in _VOID_ELEMENTS:
            self._open.append(element)

    @override
    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        _ = self._append(tag, attrs)

    @override
    def handle_endtag(self, tag: str) -> None:
        for depth in range(len(self._open) - 1, 0, -1):
            if self._open[depth].tag == tag:
                del self._open[depth:]
                return

    @override
    def handle_data(self, data: str) -> None:
        current = self._open[-1]
        current.children.append(_Raw(data) if current.tag in _RAW_TEXT_ELEMENTS else data)

    @override
    def handle_comment(self, data: str) -> None:
        self._open[-1].children.append(_Raw(f"<!--{data}-->"))

    @override
    def handle_decl(self, decl: str) -> None:
        self._open[-1].children.append(_Raw(f"<!{decl}>"))

    @override
    def unknown_decl(self, data: str) -> None:
        self._open[-1].children.append(_Raw(f"<![{data}]]>"))

    @override
    def handle_pi(self, data: str) -> None:
        self._open[-1].children.append(_Raw(f"<?{data}>"))

    def _append(self, tag: str, attrs: list[tuple[str, str | None]]) -> _Element:
        attributes: dict[str, str] = {}
        for name, value in attrs:
            _ = attributes.setdefault(name, value or "")
        element = _Element(tag, attributes)
        self._open[-1].children.append(element)
        return element
