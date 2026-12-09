# Test fixtures

## Recorded attestations

[`attestation_vectors.py`](attestation_vectors.py) keeps attestations real authenticators made,
each as its recorded parts: the statement, the authenticator data and the hash of the client
data it was signed over. They check that every attestation format the package accepts is read
and given the type it proves.

| Vector | Format | Taken from |
|---|---|---|
| `NONE` | `none` | python-fido2 2.3.0, `tests/test_attestation.py`, `test_none_attestation` |
| `PACKED_BASIC` | `packed`, with a certificate | the same file, `test_packed_attestation` |
| `FIDO_U2F` | `fido-u2f` | the same file, `test_fido_u2f_attestation` |
| `TPM` | `tpm` | the same file, `test_tpm_windows_hello_attestation` |
| `APPLE` | `apple` | the same file, `test_apple_attestation` |
| `ANDROID_SAFETYNET` | `android-safetynet` | the same file, `test_android_safetynet_attestation` |

The source is [python-fido2](https://github.com/Yubico/python-fido2/blob/2.3.0/tests/test_attestation.py)
at its `2.3.0` tag, released under the BSD 2-Clause license, copyright Yubico AB. The values are
copied unchanged; the CBOR attestation object each one is put together into is written by
[`tests/support/cbor.py`](../support/cbor.py).

A `packed` attestation signed by the credential's own key — self attestation — is not
recorded: the tests make one with a key they generate.
