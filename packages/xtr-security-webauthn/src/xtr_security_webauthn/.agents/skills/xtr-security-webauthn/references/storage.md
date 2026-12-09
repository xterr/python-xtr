# Where passkeys live

| `persistence` | Stores |
|---|---|
| `InMemoryPersistenceConfig()` | this process — tests and demonstrations |
| `OrmPersistenceConfig(connection="default", table_prefix="webauthn_")` | `webauthn_user_entity`, `webauthn_credential_record` on the connection; the `orm` extra and the orm bundle; a revision from `orm:migrations:diff` |
| `CustomPersistenceConfig(credential_record_repository=..., user_entity_repository=..., credentials_revoker=...)` | the application's registered services; one unnamed refuses when first asked |
| unset | every store refuses when first asked, naming `persistence` |

Contracts, all async — the two stores from `xtr_security_webauthn.repository`, the revoker from
`xtr_security_webauthn.service`:

- `CredentialRecordRepositoryInterface`: `find_one_by_credential_id`, `find_all_for_user_entity`,
  `save_credential_record` (one INSERT; `CredentialAlreadyRegisteredError` on a held id),
  `record_usage` (one conditional UPDATE on the usage count, refusing the last challenge),
  `update_label`, `remove_credential_record` (conditional on the user handle).
- `PublicKeyCredentialUserEntityRepositoryInterface`: `find_one_by_user_identifier(realm, user)`,
  `find_one_by_user_handle`, `save_user_entity` (one INSERT, `False` when held; refuses the 64-zero
  placeholder handle), `remove_user_entity`.
- `CredentialsRevokerInterface.revoke_credentials_for_user(realm, user)`: records first, the
  entity last.

Every write a ceremony depends on is one conditional statement — never read, check, save.

Own classes: mix `CredentialRecordMappingMixin` / `UserEntityMappingMixin`
(`xtr_security_webauthn.persistence.mapping`) with `AbstractCredentialRecord` /
`AbstractUserEntity` on your declarative base, declare the shipped keys, and name the class in
`CredentialRecordConfig(classname=...)` / `UserEntityConfig(classname=...)`.
