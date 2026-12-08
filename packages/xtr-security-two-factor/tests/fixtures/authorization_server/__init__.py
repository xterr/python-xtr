"""A deployment of the authorization server whose end-users sign in with a second step.

The login firewall claims every path: the login form, the code form and the
authorization endpoint. An end-user proving the password of an account with a
second factor holds a pending sign-in until the code is given. The provider of
OpenID Connect is listed beside the server where a test asks for it; its prompt
step is then listed in the login firewall's chain.
"""

from __future__ import annotations
