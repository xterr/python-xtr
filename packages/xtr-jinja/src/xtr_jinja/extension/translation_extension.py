"""The ``trans`` filter, the ``t`` function and the trans tags, over the application translator."""

from __future__ import annotations

import functools
from typing import TYPE_CHECKING, final, override

import jinja2.ext
from xtr_translation import TranslatableMessage

# Read at runtime: the container builds the extension from its constructor's annotations.
from xtr_translation_contracts import TranslatableInterface, TranslatorInterface

from xtr_jinja.exception import LogicError

from .abstract_extension import AbstractExtension
from .trans_default_domain_tag import TransDefaultDomainTag
from .trans_tag import TRANS_ATTRIBUTE, TransTag

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    from jinja2.runtime import Context

__all__ = ["TranslationExtension"]


@final
class TranslationExtension(AbstractExtension):
    """Translates messages in templates through ``translator``.

    ``{{ 'Hello %name%'|trans({'%name%': name}, 'greetings') }}`` translates a message;
    ``t('Hello')`` makes one to translate later — ``{{ t('Hello')|trans }}``; ``{% trans %}``
    and ``{% trans_default_domain %}`` are the tags. A translation written by the filter is
    escaped like any other value.
    """

    __slots__ = ("_translator",)

    def __init__(self, translator: TranslatorInterface) -> None:
        """Translate through ``translator``."""
        self._translator = translator

    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        # The engine reads what to pass first from an attribute, which a bound method cannot
        # take: the marker goes on a partial of it.
        return {"trans": jinja2.pass_context(functools.partial(self._trans_in_context))}

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return {"t": self.create_translatable}

    @override
    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        return (TransTag, TransDefaultDomainTag)

    @override
    def get_environment_attributes(self) -> Mapping[str, object]:
        return {TRANS_ATTRIBUTE: self.trans}

    def trans(
        self,
        message: str | TranslatableInterface | None,
        arguments: Mapping[str, object] | str | None = None,
        domain: str | None = None,
        locale: str | None = None,
        count: int | None = None,
    ) -> str:
        """Return ``message`` translated, empty for no message.

        Args:
            message: The message, or a translatable carrying its own parameters and domain.
            arguments: The parameters written into a text message — or, for a translatable,
                the locale, as ``locale`` gives it too.
            domain: The domain of a text message; the default one when ``None``.
            locale: The locale to translate into; the translator's when ``None``.
            count: The number picking the plural form, written in as ``%count%``.

        Raises:
            LogicError: When a translatable is given parameters, or a text message a locale
                in place of its parameters.
        """
        if isinstance(message, TranslatableInterface):
            if isinstance(arguments, str):
                locale = arguments if locale is None else locale
            elif arguments:
                raise LogicError(
                    "A translatable message carries its own parameters: the second argument "
                    "of the trans filter is its locale, as a string."
                )
            if isinstance(message, TranslatableMessage) and not message.get_message():
                return ""
            return message.trans(self._translator, locale)
        if isinstance(arguments, str):
            raise LogicError(
                "The second argument of the trans filter is the message's parameters; only a "
                "translatable message takes its locale there."
            )
        text = "" if message is None else str(message)
        if not text:
            return ""
        parameters = dict(arguments or {})
        if count is not None:
            parameters["%count%"] = count
        return self._translator.trans(text, parameters, domain, locale)

    def _trans_in_context(  # noqa: PLR0913, PLR0917 — the engine's context, then the filter's five, passed by position
        self,
        context: Context,
        message: str | TranslatableInterface | None,
        arguments: Mapping[str, object] | str | None = None,
        domain: str | None = None,
        locale: str | None = None,
        count: int | None = None,
    ) -> str:
        """Return :meth:`trans`'s translation: the ``trans`` filter, the context left unread.

        The filter asks for the context so the engine calls it as the template renders. A
        filter asking for nothing is called while the template compiles when its arguments
        are constants — ``{{ 'Hello'|trans }}`` — whatever ``optimized`` says, and the
        translation into the locale of that moment would be kept in the compiled template, in
        memory and in the compiled-template cache, for every render after it.
        """
        del context
        return self.trans(message, arguments, domain, locale, count)

    def create_translatable(
        self,
        message: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
    ) -> TranslatableMessage:
        """Return ``message`` to translate later, with its parameters and domain: ``t()``."""
        return TranslatableMessage(message, parameters, domain)
