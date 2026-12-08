"""The columns an application's own enrolment class inherits."""

from __future__ import annotations

from datetime import datetime  # noqa: TC003 — read at runtime by the ORM

from sqlalchemy.orm import Mapped  # noqa: TC002 — read at runtime by the ORM

from ._tables import (
    ALGORITHM_COLUMN,
    CONFIRMED_AT_COLUMN,
    CONFIRMED_COLUMN,
    CREATED_AT_COLUMN,
    DIGITS_COLUMN,
    LAST_USED_AT_COLUMN,
    LAST_USED_TIME_STEP_COLUMN,
    PERIOD_COLUMN,
    REALM_COLUMN,
    SECRET_COLUMN,
    USER_IDENTIFIER_COLUMN,
)

__all__ = ["TotpCredentialMappingMixin"]


class TotpCredentialMappingMixin:
    """Declares an authenticator-app enrolment's columns, and nothing about its table.

    What an application mixes into its own enrolment class so the package's
    columns come along. It has no table and no identifier of its own on
    purpose: which column identifies an enrolment is the application's to
    choose — the primary key on a base of its own, or a unique column beside
    an existing key on a base that already has one.

    An application's class is then its own three parts: this mixin for the
    columns,
    :class:`~xtr_security_two_factor.model.abstract_totp_credential.AbstractTotpCredential`
    for the behaviour, and its declarative base for the mapping::

        class AppTotpCredential(TotpCredentialMappingMixin, AbstractTotpCredential, Base):
            __tablename__ = "app_totp_credential"
            __table_args__ = (UniqueConstraint("realm", "user_identifier", "confirmed"),)

            _identifier = mapped_column("identifier", String(64), primary_key=True)
            device_name = mapped_column("device_name", String(64), nullable=True)

    A user has one confirmed enrolment per realm and one begun, and the unique
    key over ``realm``, ``user_identifier`` and ``confirmed`` is what holds
    that against two enrolments begun at once: the table the package ships
    carries one, and an application's own table declares it, as above.

    Every column lands on the private attribute the model already keeps the
    value in, so a row read back is the model it was written from and no
    conversion sits in between. The constructor is the model's own and a load
    never runs it: a stored enrolment comes back with what was stored.
    """

    _realm: Mapped[str] = REALM_COLUMN.for_class()
    _user_identifier: Mapped[str] = USER_IDENTIFIER_COLUMN.for_class()
    _secret: Mapped[str] = SECRET_COLUMN.for_class()
    _algorithm: Mapped[str] = ALGORITHM_COLUMN.for_class()
    _digits: Mapped[int] = DIGITS_COLUMN.for_class()
    _period: Mapped[int] = PERIOD_COLUMN.for_class()
    _created_at: Mapped[datetime] = CREATED_AT_COLUMN.for_class()
    _confirmed: Mapped[bool] = CONFIRMED_COLUMN.for_class()
    _confirmed_at: Mapped[datetime | None] = CONFIRMED_AT_COLUMN.for_class()
    _last_used_time_step: Mapped[int | None] = LAST_USED_TIME_STEP_COLUMN.for_class()
    _last_used_at: Mapped[datetime | None] = LAST_USED_AT_COLUMN.for_class()
