"""One call a builder made to Gotenberg while a request was profiled, as the panel shows it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["TracedCall"]


@final
@dataclass(slots=True)
class TracedCall:
    """What one call sent, what came back, and how long Gotenberg took to answer.

    Recorded as the call is made, so calls keep the order they were made in, and completed
    once Gotenberg answers — mutable for that alone. What was sent is plain data already,
    masked when recorded: a builder's payload holds passwords and files the profile must never
    keep. Only the head of the answer is read; its body is the caller's, read once.

    Attributes:
        builder: The class name of the builder sending to the route; ``None`` for a route no
            builder sends to.
        endpoint: The route called, relative to the server: ``forms/pdf/merge``.
        fields: The form fields sent, as a
            :func:`~xtr_http_kernel.data_collector.clone_var` tree — every credential masked,
            a JSON list or object parsed, a file by its name alone.
        headers: The headers sent, as ``Name: value`` lines, every credential masked.
        status: The status Gotenberg answered with; ``None`` until it answers, or when it
            never did.
        file_name: The name Gotenberg gave the file it answered with.
        content_type: What Gotenberg answered with: ``application/pdf``, ``image/png``...
        size: The length of that answer, as Gotenberg announced it; ``None`` when it streams
            an answer of unknown length, as a read route does.
        gotenberg_version: The release the server said it runs.
        duration_ms: How long Gotenberg took to answer; ``None`` while it works.
        error: The class and the message of what the call raised, the credential of a URL it
            quotes masked; ``None`` when it did not.
    """

    builder: str | None
    endpoint: str
    fields: dict[str, object]
    headers: tuple[str, ...]
    status: int | None = None
    file_name: str | None = None
    content_type: str | None = None
    size: int | None = None
    gotenberg_version: str | None = None
    duration_ms: float | None = None
    error: dict[str, str] | None = None

    def to_data(self) -> dict[str, object]:
        """Return the call as the JSON-safe mapping a profile keeps."""
        return {
            "builder": self.builder,
            "endpoint": self.endpoint,
            "fields": self.fields,
            "headers": list(self.headers),
            "status": self.status,
            "file_name": self.file_name,
            "content_type": self.content_type,
            "size": self.size,
            "gotenberg_version": self.gotenberg_version,
            "duration_ms": self.duration_ms,
            "error": self.error,
        }
