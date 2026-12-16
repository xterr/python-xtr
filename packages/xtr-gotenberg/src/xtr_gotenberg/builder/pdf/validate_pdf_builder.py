"""The builder checking each PDF against a conformance profile."""

from __future__ import annotations

from typing import Final, Self, final, override

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import RemediationProfile
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage._option_checks import is_profile_pair

from ._read_route import ReadRouteBuilder

__all__ = ["ValidatePdfBuilder"]

_PROFILE: Final = "profile"


@final
class ValidatePdfBuilder(ReadRouteBuilder):
    """Checks each PDF against a conformance profile — PDF/A, PDF/UA, or a Factur-X invoice.

    Sends to ``forms/pdf/validate``; ``generate()`` hands back the verdict on each PDF, keyed
    by its name: the profiles checked, whether it is compliant, and each violation found. A
    PDF that does not conform is no error: the verdict says so.
    """

    @configuration_node
    def profile(self, *profiles: RemediationProfile) -> Self:
        """Say which profile each PDF is checked against; the route needs one.

        A request given none is refused when the document is asked for, before anything is
        sent.

        Args:
            *profiles: One profile; or a PDF/A profile, or Factur-X, with the PDF/UA profile
                of its PDF version — PDF/UA-1 with PDF/A-1 to PDF/A-3 and Factur-X, PDF/UA-2
                with PDF/A-4 — in either order, for the PDF to be checked against both. None
                at all unsets the profile.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When more than two profiles are given, or two
                that are no such pair; the profile given before is then kept.
        """
        match profiles:
            case ():
                self.get_body_bag().unset(_PROFILE)
            case (single,):
                self.get_body_bag().set(_PROFILE, single)
            case (first, second) if is_profile_pair(first, second):
                self.get_body_bag().set(_PROFILE, profiles)
            case _:
                raise InvalidBuilderConfigurationError(
                    "A PDF is checked against one profile, or a PDF/A profile, or Factur-X, "
                    "paired with the PDF/UA profile of its PDF version — PDF/UA-1 with PDF/A-1 "
                    f"to PDF/A-3 and Factur-X, PDF/UA-2 with PDF/A-4; got {', '.join(profiles)}"
                )
        return self

    @property
    @override
    def _endpoint(self) -> str:
        """The route checking each PDF against a profile."""
        return "forms/pdf/validate"

    @override
    def _validate(self) -> None:
        """Refuse a request with no PDF to check, or no profile to check it against.

        Raises:
            MissingRequiredFieldError: When no PDF is given in any way, or no profile is.
        """
        super()._validate()
        if self.get_body_bag().get(_PROFILE) is None:
            raise MissingRequiredFieldError(
                "The forms/pdf/validate route needs profile(): the conformance profile each "
                "PDF is checked against"
            )
