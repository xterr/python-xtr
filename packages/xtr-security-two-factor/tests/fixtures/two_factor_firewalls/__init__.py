"""Firewalls with and without a second step, wired through the bundle in a real kernel.

The kernel is built as ``app.py`` builds it, or in one of the environments
``config.py`` names, and served by ``tests.support.served``: a firewall signing
users in with a form and a code, one with a form alone, and — in the JSON
environment — one signing a client speaking JSON in, its code in JSON too.
"""

from __future__ import annotations
