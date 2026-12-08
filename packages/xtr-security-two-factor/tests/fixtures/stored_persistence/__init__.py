"""The second step's bundle keeping the users' second factors in a database.

``config.py`` names a database persistence on the default connection, whose
URL each test points at a SQLite file of its own; one environment names the
application's own enrolment class, and one leaves the orm bundle out.
"""

from __future__ import annotations
