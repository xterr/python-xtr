"""Hands out the files of one asset package: only those its gate lets through."""

from __future__ import annotations

import os
import posixpath
from http import HTTPStatus
from typing import TYPE_CHECKING, Final, assert_never, cast, final, override

from starlette.datastructures import Headers
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, PlainTextResponse
from starlette.staticfiles import NotModifiedResponse, StaticFiles

from xtr_asset.allow_list import AllowList
from xtr_asset.manifest.manifest_interface import ManifestInterface

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from starlette.responses import Response
    from starlette.staticfiles import PathLike
    from starlette.types import Scope

    from xtr_asset.cache_policy import CachePolicy

__all__ = ["AssetResponder"]

_NOSNIFF: Final = {"x-content-type-options": "nosniff"}
"""Forbids a browser to guess a media type: a file is used as the type it is served as."""

_VALIDATORS: Final = ("etag", "last-modified")


@final
class AssetResponder(StaticFiles):
    """Hands out the files under one directory that a package's gate lets through.

    The gate is the package's manifest — only a file it names is handed out —
    or, for a package without one, an :class:`~xtr_asset.AllowList`. It is
    asked before anything on disk is looked at, so a path it refuses never
    reaches the filesystem; a path it lets through is still looked up only
    inside the directory, and a link leading out of it is not followed.

    Each file carries the ``Cache-Control`` of the package's
    :class:`~xtr_asset.CachePolicy` and ``X-Content-Type-Options: nosniff``;
    conditional requests (``304 Not Modified``) and ranges (``206``) are
    answered for it. Whatever is refused — a path the gate does not let
    through, a file missing, a directory, a method that reads nothing — is
    answered with its status as plain text, with ``nosniff`` too. No
    directory is ever listed, and no file is changed on its way out.

    The directory is read at the first request, never when this is built. A
    manifest that cannot be read fails that request with its
    :class:`~xtr_asset.ManifestError`.

    An ASGI application of its own, it can be mounted as is; the
    application's HTTP kernel hands requests to it through
    :class:`~xtr_asset.event_listener.AssetRequestListener`.
    """

    def __init__(
        self, directory: Path, gate: ManifestInterface | AllowList, cache_policy: CachePolicy
    ) -> None:
        """Hand out what ``gate`` lets through of ``directory``, kept as ``cache_policy`` says."""
        super().__init__(directory=directory, check_dir=False, follow_symlink=False)
        self._gate = gate
        self._cache_policy = cache_policy

    @override
    async def get_response(self, path: str, scope: Scope) -> Response:
        """Answer with the file at ``path``, once the gate lets it through.

        ``path`` is relative to the directory, as the server decoded it; it is
        asked about in its normalised form, with ``/`` between directories,
        and that same form is what is looked up.
        """
        relative = posixpath.normpath(path.replace(os.sep, "/"))
        if not await self._lets_through(relative):
            return _refusal(HTTPStatus.NOT_FOUND)
        try:
            return await super().get_response(relative, scope)
        except HTTPException as refused:
            # Answered here: the kernel hands the request over outside the
            # framework's own handling of these.
            return _refusal(HTTPStatus(refused.status_code), refused.headers)

    @override
    def file_response(
        self,
        full_path: PathLike,
        stat_result: os.stat_result,
        scope: Scope,
        status_code: int = 200,
    ) -> Response:
        """Answer with the file, kept as the cache policy says; unchanged, with its head alone."""
        response = FileResponse(full_path, status_code=status_code, stat_result=stat_result)
        response.headers.update({"cache-control": self._cache_policy.cache_control, **_NOSNIFF})
        if not self._cache_policy.validated:
            for validator in _VALIDATORS:
                del response.headers[validator]
            _ignore_conditional_range(scope)
            return response
        if self.is_not_modified(response.headers, Headers(scope=scope)):
            not_modified = NotModifiedResponse(response.headers)
            # The head of a 304 keeps only the headers caches read, nosniff not among them.
            not_modified.headers.update(_NOSNIFF)
            return not_modified
        return response

    async def _lets_through(self, path: str) -> bool:
        match self._gate:
            case AllowList() as allow_list:
                return allow_list.allows(path)
            case ManifestInterface() as manifest:
                return path in await manifest.files()
            case _:  # pragma: no cover -- exhaustive over the gates
                assert_never(self._gate)


def _refusal(status: HTTPStatus, headers: Mapping[str, str] | None = None) -> Response:
    """Answer ``status`` as plain text, forbidding a browser to read it as anything else."""
    return PlainTextResponse(
        status.phrase, status_code=status, headers={**(headers or {}), **_NOSNIFF}
    )


def _ignore_conditional_range(scope: Scope) -> None:
    """Drop a range asked for on condition of a validator, from a file carrying none.

    The condition names an ``ETag`` or a ``Last-Modified`` the file never
    carries, so it cannot hold, and the whole file is sent instead.
    """
    headers = cast("list[tuple[bytes, bytes]]", scope["headers"])  # ASGI: the request's headers
    if any(name == b"if-range" for name, _ in headers):
        scope["headers"] = [(name, value) for name, value in headers if name != b"range"]
