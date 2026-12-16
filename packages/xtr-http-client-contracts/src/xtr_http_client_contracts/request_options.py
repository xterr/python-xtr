"""Everything a request can be asked to do, as one typed mapping."""

from __future__ import annotations

from typing import TYPE_CHECKING, TypedDict

if TYPE_CHECKING:
    from collections.abc import AsyncIterable, Mapping, Sequence

__all__ = ["RequestOptions"]


class RequestOptions(TypedDict, total=False):
    """How a request is to be made, beyond its method and URL.

    Every option is optional, and an option left out is one nobody asked
    about: the client fills it in from its own defaults, which start at
    :data:`OPTIONS_DEFAULTS
    <xtr_http_client_contracts.options_defaults.OPTIONS_DEFAULTS>`. The same
    keys are what :meth:`HttpClientInterface.with_options
    <xtr_http_client_contracts.http_client_interface.HttpClientInterface.with_options>`
    takes, where they become the defaults of the client it returns.

    A name not listed here is refused. ``extra`` carries what one client
    understands and another has no use for, so entries in it may be ignored.

    Attributes:
        auth_basic: Credentials for basic authentication: ``"user:password"``,
            or the user alone, or the two as a tuple. ``None`` sends none.
        auth_bearer: A token to send as a bearer credential. ``None`` sends
            none.
        query: Parameters to merge into the URL's query string. A scalar is one
            value; a sequence repeats the name once per item. ``None``, booleans
            and nested mappings are not accepted. They win over a parameter of
            the same name already in the URL.
        headers: Headers to send, a mapping of name to one value or several.
        body: What to send as the request body. Bytes or text go as they are;
            a mapping is sent as an HTML form; an async iterable of bytes is
            sent as it is produced, which is how a body too large to hold is
            uploaded. A mapping holding a binary file object among its values
            — what ``open(path, "rb")`` returns, or an ``io.BytesIO`` — is
            sent as ``multipart/form-data`` instead: each plain value as a
            part of its own, each file as a part whose file name is the last
            component of the file's ``name`` (``unknown`` when it has none)
            and whose content type is guessed from that name by
            ``mimetypes.guess_type``, else ``application/octet-stream``. A
            ``Content-Type: multipart/form-data; boundary=...`` header set by
            the caller keeps its boundary; any other content type is replaced
            by one naming the boundary the client picks. The file is read
            synchronously while the body is sent, which suits uploads of a
            modest size. In such a body every other value is a string, bytes,
            a number, a boolean (sent as ``true`` or ``false``), ``None`` or a
            list of them, one part per item; a nested mapping or list is
            refused with an ``InvalidArgumentError`` naming the field — encode
            it, as JSON say, first. A mapping without a file stays url-encoded,
            unless the caller set a ``Content-Type: multipart/form-data;
            boundary=...`` header: that asks for multipart, as a server reading
            no other kind of form needs, so the mapping is sent as
            ``multipart/form-data`` with that boundary, every value a part as
            above, in the mapping's order, with a ``Content-Length``. A
            multipart content type naming no boundary asks for nothing: it is
            no way to label a form, so leave it to the client.

            A mapping holding a :class:`MultipartFile
            <xtr_http_client_contracts.multipart_file.MultipartFile>` among its
            values is the way to upload files of any size: the whole body is
            sent as ``multipart/form-data``, written out while it is sent and
            never held. Every value is a part, in the mapping's order: plain
            values exactly as above, a binary file object as a file part as
            above, and each ``MultipartFile`` as its content — the bytes, the
            file its path names, or what its async iterable produces —
            labelled with its ``filename`` and ``content_type``. A value may
            also be a list or a tuple of ``MultipartFile``, which is how several
            files go under one name: each file is a part of its own under that
            name, in the list's order. Such a list holds files alone — one
            mixing a ``MultipartFile`` with a plain value or a file object is
            refused with an ``InvalidArgumentError`` naming the field.
            The body declares a ``Content-Length`` when the size of every part
            is known in advance, as it is for bytes and for paths, and is sent
            chunked when an async iterable is among them. Every path is checked
            before anything is sent: one naming no file to read is refused
            with an ``InvalidArgumentError`` naming it. A caller-set boundary
            is kept, as above.

            A body that comes from an async iterable — the whole body, or a
            ``MultipartFile`` within it, a list's included — is sent once and
            cannot be sent again: following a 307 or 308, which repeats the
            body, fails with a ``TransportError`` saying so, and a client that
            retries makes a single attempt. So is a mapping holding a binary
            file object that cannot seek, which is read once, from where it
            stands. A ``MultipartFile`` of bytes or of a path, and a file
            object that can seek, is sent again whenever it has to be.
        json: A value to send as a JSON body. The client encodes it and sets
            a JSON content type unless ``headers`` already names one. Setting
            both this and ``body`` is refused.
        user_data: Anything the caller wants to find again on the response,
            under the ``user_data`` entry of ``get_info()``. Never read by
            the client.
        max_redirects: How many redirects to follow. Zero or less follows
            none, which leaves the 3xx to be answered with.
        http_version: The HTTP version to ask for — ``"1.0"``, ``"1.1"``,
            ``"2"`` or ``"2.0"``. ``None`` leaves the client to use the best
            version the connection offers.
        base_uri: The URI a relative URL is resolved against. A sequence of
            them is only for a client that retries, which moves along it from
            one attempt to the next.
        buffer: Whether the response body is kept, so it can be read again —
            the default — or read once, straight off the network, and kept
            nowhere, which is how a body too large to hold is passed on.
            A body not kept reads forward only: ``get_body()`` is a stream
            that cannot be rewound, whose ``read`` hands over what arrives
            next. ``get_content()``, ``to_array()`` and the stream's
            ``get_contents()`` read it whole while none of it has been read
            yet. Once any of it has been, reading it whole again raises, and
            so does rewinding — a ``TransportError`` from the response, a
            ``RuntimeError`` from the stream. Only the caller reads it: a
            client that traces, profiles or retries neither reads nor keeps
            such a body.
        timeout: How long the transfer may go quiet for, in seconds. ``None``
            is 60 seconds.
        max_duration: How long the whole request and response may take, in
            seconds. Zero is unlimited.
        max_connect_duration: How long resolving, connecting and the TLS
            handshake may take, in seconds. Zero is unlimited.
        resolve: Host to IP address, used instead of asking a resolver. This
            is what pins a request to an address that has already been
            checked, so that nothing can change under it between the check
            and the connection. It pins the request it is given with only.
        proxy: The proxy to go through, as a URL.
        verify_peer: Whether to check that the peer's certificate is trusted.
        verify_host: Whether to check that the certificate is for the host
            being asked for.
        cafile: A file of certificates to trust instead of the defaults.
        capath: A directory of certificates to trust instead of the defaults.
        local_cert: A client certificate to present.
        local_pk: The private key of ``local_cert``, when it is kept apart.
        passphrase: The passphrase of ``local_pk``.
        max_retries: How many times a client that retries may try the request
            again. A client that does not retry ignores it.
        extra: Additional options a client may ignore when it does not
            support them, unlike the regular options it must refuse:
            ``use_persistent_connections`` says whether to use persistent
            connections where supported, ``trace_content`` whether a tracing
            client keeps the bodies, ``trace_masked_headers`` the headers —
            one name or a collection of them — whose values a tracing client
            keeps masked, as it keeps ``Authorization``.
    """

    auth_basic: str | tuple[str] | tuple[str, str] | None
    auth_bearer: str | None
    query: Mapping[str, str | int | float | Sequence[str | int | float]]
    headers: Mapping[str, str | Sequence[str]]
    body: bytes | str | Mapping[str, object] | AsyncIterable[bytes]
    json: object
    user_data: object
    max_redirects: int
    http_version: str | None
    base_uri: str | Sequence[str] | None
    buffer: bool
    timeout: float | None
    max_duration: float
    max_connect_duration: float
    resolve: Mapping[str, str]
    proxy: str | None
    verify_peer: bool
    verify_host: bool
    cafile: str | None
    capath: str | None
    local_cert: str | None
    local_pk: str | None
    passphrase: str | None
    max_retries: int
    extra: Mapping[str, object]
