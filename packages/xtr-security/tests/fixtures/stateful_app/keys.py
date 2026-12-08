"""The key the stateful fixture's login mints the application's own tokens with.

Generated once at import: its private half signs what the token-generate
command mints, and a test reads a minted token back against it.
"""

from __future__ import annotations

import json
from typing import Final

from joserfc.jwk import KeySet, RSAKey

__all__ = ["MINTING_KEY", "MINTING_KEYSET"]

#: The key a minted token is signed with.
MINTING_KEY: Final = RSAKey.generate_key(2048, parameters={"kid": "minting-1"})

#: The key set the login's token generator is configured with, its private half included.
MINTING_KEYSET: Final = json.dumps(KeySet([MINTING_KEY]).as_dict(private=True))
