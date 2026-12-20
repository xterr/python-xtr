"""A served application loading a build's entry and writing inline code, for the bridge tests.

The kernel scans this package for its configuration: an ``app`` asset package reading the
fixture's manifest under ``/build``, and an enforced policy restricting everything to the site, so
a test reads the nonce and the hashes a page asked for in the header its response carries.
"""

from __future__ import annotations
