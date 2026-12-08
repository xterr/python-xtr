"""Where a stored deployment's tables are defined, and the column type they use.

Everything here needs the ORM, xtr-orm — the package's ``orm`` extra — and the
rest of the package never imports it unless a deployment keeps its users'
second factors in a database. The mapping lives in
``xtr_security_two_factor.persistence.mapping`` and the column type it builds
the tables from in ``xtr_security_two_factor.persistence.type``.

No revision files are shipped: an application generates its own from the tables
the driver builds, so a prefix it chose or a table it maps itself is in the
revision it runs.
"""

from __future__ import annotations

__all__: list[str] = []
