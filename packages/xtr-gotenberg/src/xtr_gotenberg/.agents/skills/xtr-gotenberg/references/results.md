# Results, processors and streaming

## The three results

| Result | From | Read with |
|---|---|---|
| `GotenbergFileResult` | `generate()` of a route making a file | `process()`, `chunks()`, `to_response(factory)` |
| `GotenbergAsyncResult` | `generate_async()` | nothing, it says the request was accepted (`204`) |
| `GotenbergJsonResult` | `generate()` of a read route | `await json()` |

All have `get_status_code()` and `get_gotenberg_version()`. A file result has `get_file_name()`
(from `Content-Disposition`), `get_content_type()` and `get_content_length()`, readable before
the file. An answer that is not the one a result stands for is a `ClientError` when first read.

## Read once

A file result allows one read. After `process()`, `chunks()` or `to_response()`, another is a
`ProcessorError`. Read, process or close every result: the answer is unbuffered, so an unread
one keeps its pooled connection until it is read, processed or closed. With no processor,
`process()` reads the file to its end and keeps nothing, which is the cheapest way to say "not
wanted".

```python
from contextlib import aclosing

result = await gotenberg.pdf().html().content_raw("<p>x</p>").generate()
async with aclosing(result.chunks()) as chunks:
    first = await anext(chunks)
print(len(first))
```

## Processors

A processor is pulled from: `process(file_name, chunks)` reads the async iterator and returns
what it made. Write your own by implementing `ProcessorInterface[T]`.

| Processor | Makes | Notes |
|---|---|---|
| `NullProcessor` | `None` | what a builder without a processor runs |
| `InMemoryProcessor` | `bytes` | only for a file small enough to hold |
| `TempfileProcessor` | `IO[bytes]` | no name, removed when you close it |
| `FileProcessor(directory)` | `Path` | written in a thread beside the target and moved in whole; a name that leads out of the directory is a `ProcessorError` |
| `StorageProcessor(writer, location)` | `str` | `writer` is an xtr-storage `StorageWriterInterface`; `location` is a path or `Callable[[str | None], str]` |
| `ChainProcessor(*processors)` | `tuple` | each reads every chunk, side by side, bounded memory; one failing cancels the rest |

## As a response

`await result.to_response(factory)` with xtr-http-kernel's `StarletteHttpFactoryInterface` returns
a streamed response: Gotenberg's headers less hop-by-hop ones, `Content-Length`,
`Content-Encoding`, `Date` and `Server`; a `Content-Disposition` from `file_name(name,
disposition)`; `X-Accel-Buffering: no`. The answer is let go of when the response ends or the
client disconnects. A response made and never sent holds the answer.

## Streaming up and down

- Up: a file is a `MultipartFile(content, filename, content_type=None)`, its content bytes, a path
  or an async iterable of bytes. The form is written as it is sent. Content-Length is known unless
  an async iterable is in it. An iterable is read once: a redirect that needs it again is a
  `TransportError`.
- Gotenberg can fetch a file itself: `download_from(DownloadFrom(url, extra_http_headers=...,
  filename=...))`. It counts as an uploaded file.
- Down: the client sends `buffer=False`, so the answer is read forward and kept nowhere, not by
  retries, traces or the profiler either. A status outside 2xx is a `ClientError` that already
  read Gotenberg's message and let go of the connection.
