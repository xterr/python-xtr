"""Every entry point a profiled request loaded, and every asset path it resolved."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_http_kernel.data_collector import RequestTrace

if TYPE_CHECKING:
    from xtr_http_kernel.data_collector import ProfiledRequest

    from .asset_lookup import AssetLookup
    from .rendered_entry import RenderedEntry

__all__ = ["AssetDataCollector"]

_NAME: Final = "asset"


@final
class AssetDataCollector:
    """Keeps the entry tags and the asset URLs of the request, read off the traces it owns.

    The collector starts both traces as each profiled request arrives; a
    :class:`~xtr_asset.data_collector.TraceableEntryTagRenderer` notes each entry's tags into
    :attr:`rendered_entries`, and a :class:`~xtr_asset.data_collector.TraceablePackages` each
    path it resolves into :attr:`lookups`. They are read once the response has left too, so a
    template streamed after the headers is there whole.
    """

    __slots__ = ("_lookups", "_rendered_entries")

    def __init__(self) -> None:
        """Start with traces of its own, empty in every request until one begins."""
        self._rendered_entries: RequestTrace[RenderedEntry] = RequestTrace("asset_entries")
        self._lookups: RequestTrace[AssetLookup] = RequestTrace("asset_lookups")

    @property
    def name(self) -> str:
        """``"asset"``."""
        return _NAME

    @property
    def rendered_entries(self) -> RequestTrace[RenderedEntry]:
        """The trace a traced renderer notes each entry's tags into."""
        return self._rendered_entries

    @property
    def lookups(self) -> RequestTrace[AssetLookup]:
        """The trace a traced registry notes each resolved path into."""
        return self._lookups

    def begin_request(self) -> None:
        """Start recording the request that just arrived."""
        self._rendered_entries.begin()
        self._lookups.begin()

    def collect(self, profiled: ProfiledRequest) -> dict[str, object]:
        """Return what was rendered and resolved so far; the rest follows once it has left."""
        del profiled
        return self._read()

    def late_collect(self, data: dict[str, object], profiled: ProfiledRequest) -> dict[str, object]:
        """Return every entry and lookup of the request, a streamed template's included."""
        del data, profiled
        return self._read()

    def _read(self) -> dict[str, object]:
        entries = self._rendered_entries.entries()
        lookups = self._lookups.entries()
        return {
            "entries": [entry.to_data() for entry in entries],
            "lookups": [lookup.to_data() for lookup in lookups],
            "tag_count": sum(len(entry.tags) for entry in entries),
            "lookup_count": len(lookups),
            "dev_server": any(entry.dev_server is not None for entry in entries),
        }
