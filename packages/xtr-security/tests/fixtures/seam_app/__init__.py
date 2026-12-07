"""A fake third-party package that extends the security family through the seams.

No xtr-security code knows this package. Its bundle prepends two authenticator
factories (keys ``fake_oauth2`` and ``fake_two_step``) and a token-handler
factory onto the security config; an application configures a firewall with
them, requests authenticate through them, scopes gate routes, the second-step
factory's listener joins the chain of the firewall listing it — ordered by its
priority among the application's own steps — and ``debug:firewall`` lists the
firewalls and their chains: the proof that seams S-1 and S-2 are open, and that
an authenticator factory adds steps to its firewall's chain.
"""

from __future__ import annotations
