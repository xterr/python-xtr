"""The files a chromium route reads beside the page: the page itself, its header, its assets."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Final, assert_never, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.builder.builder_interface import BuilderInterface
from xtr_gotenberg.decorator import normalize_payload
from xtr_gotenberg.exception import (
    GotenbergRuntimeError,
    InvalidBuilderConfigurationError,
    LogicError,
    PartRenderingError,
)
from xtr_gotenberg.stage._option_checks import is_http_url

if TYPE_CHECKING:
    from collections.abc import Iterator

    from xtr_jinja import TemplateRendererInterface

    from xtr_gotenberg.asset import AssetBaseDirFormatter

__all__ = ["BUILDER_CONTEXT_KEY", "PartBehavior"]

BUILDER_CONTEXT_KEY: Final = "_gotenberg_builder"
"""The name a template is given the builder rendering it under.

A template helper reads it from the render context to reach the builder — to upload an
asset the template links to — so nothing about the builder outlives the render.
"""

_FILES: Final = "files"


@final
@dataclass(frozen=True, slots=True)
class _Template:
    """A part still to be rendered: the template's name, and the context it is rendered with."""

    name: str
    context: Mapping[str, object]


type _Part = MultipartFile | _Template


@final
@dataclass(frozen=True, slots=True)
class _Slots:
    """What a builder holds under ``files``: each slot's parts, by the name they are sent as."""

    parts: Mapping[str, Mapping[str, _Part]]


class PartBehavior(BuilderInterface, ABC):
    """The files sent under ``files`` beside the page, each kept in a slot of its own.

    The page, its header and its footer each fill a slot named after the part, and the
    assets the page loads share one; setting a slot replaces what it held, and leaves the
    others alone. Every part goes under ``files``, keyed by Gotenberg by its name, beside the
    files the stages read — so this is the only behaviour of a builder writing ``files``.

    A part given as a template is rendered when the document is asked for, by
    :meth:`_prepare`, through :attr:`_template_renderer`; a part named by a short path is
    found through :attr:`_asset_base_dir_formatter`. A builder mixing this in supplies both.
    """

    @property
    @abstractmethod
    def _template_renderer(self) -> TemplateRendererInterface | None:
        """What renders a part from a template; ``None`` when xtr-jinja is not installed."""

    @property
    @abstractmethod
    def _asset_base_dir_formatter(self) -> AssetBaseDirFormatter:
        """Where an asset or an HTML file named by a short path is found."""

    async def _prepare(self) -> None:
        """Render each part given as a template, in the order the parts were given.

        A template is rendered once: what it rendered takes its place, so the request is
        sent with the HTML the template gave, and asking for the document again sends it
        again. This ends the chain of preparations: a mixin knows the builder only by its
        interface, which has no ``_prepare()`` to hand on to, and the builder's own does
        nothing. A builder preparing more overrides this and awaits ``super()._prepare()``;
        no other behaviour it mixes in overrides ``_prepare()``.

        Raises:
            PartRenderingError: When a template cannot be rendered, the error as its cause.
        """
        for slot, parts in self._held().items():
            for name, part in parts.items():
                match part:
                    case _Template():
                        rendered = await self._rendered(name, part)
                        # Read again, not from ``parts``: the template's helpers ran on the
                        # builder as it rendered.
                        self._set_parts(slot, {**self._parts_in(slot), name: rendered})
                    case MultipartFile():
                        pass
                    case _:  # pragma: no cover -- exhaustive over what a part is
                        assert_never(part)

    def _parts_in(self, slot: str) -> Mapping[str, _Part]:
        """Return the parts ``slot`` holds, by the name each is sent as."""
        return self._held().get(slot, {})

    def _set_parts(self, slot: str, parts: Mapping[str, _Part]) -> None:
        """Hold ``parts`` in ``slot``, in place of what it held; none at all empties it."""
        slots = dict(self._held())
        if parts:
            slots[slot] = dict(parts)
        else:
            _ = slots.pop(slot, None)
        if slots:
            self.get_body_bag().set(_FILES, _Slots(slots))
        else:
            self.get_body_bag().unset(_FILES)

    def _set_html(self, part: str, html: str) -> None:
        """Send ``html`` as ``part``; empty, send no such part."""
        self._set_parts(part, {part: MultipartFile(html.encode(), part)} if html else {})

    def _set_html_file(self, part: str, path: str | os.PathLike[str]) -> None:
        """Send the file at ``path`` as ``part``, whatever the file's own name.

        Raises:
            InvalidBuilderConfigurationError: When no file is found where ``path`` says.
        """
        self._set_parts(part, {part: MultipartFile(self._existing_file(path), part)})

    def _set_template(self, part: str, template: str, context: Mapping[str, object] | None) -> None:
        """Send ``part`` rendered from ``template`` once the document is asked for.

        The context is copied, so what is rendered is what was given now. No template at all
        sends no such part.

        Raises:
            GotenbergRuntimeError: When the builder has no template renderer.
            InvalidBuilderConfigurationError: When ``context`` uses the name the builder is
                given to the template under.
        """
        if not template:
            self._set_parts(part, {})
            return
        _ = self._renderer()
        given = {} if context is None else dict(context)
        if BUILDER_CONTEXT_KEY in given:
            raise InvalidBuilderConfigurationError(
                f"A template is given the builder under {BUILDER_CONTEXT_KEY!r}, so its context "
                "cannot use that name: rename the variable"
            )
        self._set_parts(part, {part: _Template(template, given)})

    def _existing_file(self, path: str | os.PathLike[str]) -> Path:
        """Return the file ``path`` names, found in the asset directories when relative.

        Looks at the file system, on the calling thread.

        Raises:
            InvalidBuilderConfigurationError: When ``path`` is a URL, which cannot be uploaded,
                or no file is found where it says.
        """
        named = os.fspath(path)
        if is_http_url(named):
            raise InvalidBuilderConfigurationError(
                f"{named!r} is a URL, and only a file is uploaded beside the page: link to it "
                "from the page, which loads it itself, or have Gotenberg fetch it with "
                "download_from()"
            )
        return Path(self._asset_base_dir_formatter.resolve(named))

    def _renderer(self) -> TemplateRendererInterface:
        """Return the builder's template renderer.

        Raises:
            GotenbergRuntimeError: When it has none.
        """
        renderer = self._template_renderer
        if renderer is None:
            raise GotenbergRuntimeError(
                "Rendering a part from a template needs a template renderer, which xtr-jinja "
                "provides: install xtr-jinja and activate its bundle, or give the HTML itself "
                "with the *_raw() or *_file() setter"
            )
        return renderer

    async def _rendered(self, part: str, template: _Template) -> MultipartFile:
        """Render ``template`` whole, as the file sent as ``part``.

        Raises:
            PartRenderingError: Naming the template and the part, the error as its cause.
        """
        renderer = self._renderer()
        try:
            html = await renderer.render(
                template.name, {**template.context, BUILDER_CONTEXT_KEY: self}
            )
        # Whatever a template runs may raise — a missing template, a failing helper, a
        # division by zero — and each is reported as this part failing, the error kept.
        except Exception as error:
            raise PartRenderingError(
                f"The template {template.name!r} could not be rendered into {part!r}: "
                f"{_reason(error)}"
            ) from error
        return MultipartFile(html.encode(), part)

    def _held(self) -> Mapping[str, Mapping[str, _Part]]:
        """Return the parts of every slot, as the body bag holds them."""
        return _slots_of(self.get_body_bag().get(_FILES))

    @normalize_payload(_FILES)
    def _normalize_parts(self, field: str, held: object) -> Iterator[tuple[str, object]]:
        """Send each part as a file, slot by slot.

        A part still to be rendered is not sent: asking for the document renders it first.
        """
        for parts in _slots_of(held).values():
            for part in parts.values():
                match part:
                    case MultipartFile():
                        yield field, part
                    case _Template():
                        pass
                    case _:  # pragma: no cover -- exhaustive over what a part is
                        assert_never(part)


def _reason(error: Exception) -> str:
    """Say why a template failed, in this package's words where the engine's are its own.

    A missing template is named alone: how the engine's loader looked for it — its
    namespaces, its directories — is the engine's business, and kept on the error's cause.
    """
    # Only reached through a renderer, which xtr-jinja provides, and with it the engine.
    import jinja2  # noqa: PLC0415

    match error:
        case jinja2.TemplateNotFound(name=name):
            return f"no template {name!r} was found"
        case _:
            return str(error)


def _slots_of(held: object) -> Mapping[str, Mapping[str, _Part]]:
    """Return the slots ``held`` — what the body bag holds under ``files`` — stands for.

    Raises:
        LogicError: When it is what another behaviour put there: two behaviours writing
            ``files`` on one builder would each drop the other's files.
    """
    match held:
        case _Slots(parts=parts):
            return parts
        case None:
            return {}
        case _:
            raise LogicError(
                f"'{_FILES}' holds a {type(held).__name__} another behaviour put there: a "
                "chromium builder sends its files through its page, header, footer and asset "
                f"setters, and mixes in no other behaviour writing '{_FILES}'"
            )
