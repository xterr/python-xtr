"""What a builder hands back once Gotenberg has answered.

Every result is an :class:`AbstractResult`: an answer of Gotenberg's, checked the first time
something is read off it. Which one a builder hands back says what the answer is:

- a :class:`GotenbergFileResult` is the file Gotenberg made, read once as it arrives — by a
  processor, a chunk at a time, or passed on as the response of a controller;
- a :class:`GotenbergAsyncResult` is Gotenberg's acknowledgement of a request it answers
  later, through a webhook;
- a :class:`GotenbergJsonResult` is what a read route found in the files it was sent.
"""

from __future__ import annotations

from .abstract_result import AbstractResult
from .gotenberg_async_result import GotenbergAsyncResult
from .gotenberg_file_result import GotenbergFileResult
from .gotenberg_json_result import GotenbergJsonResult

__all__ = [
    "AbstractResult",
    "GotenbergAsyncResult",
    "GotenbergFileResult",
    "GotenbergJsonResult",
]
