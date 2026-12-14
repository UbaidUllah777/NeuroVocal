"""Validate user fragments before they reach sentence generation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class InputValidationResult:
    is_valid: bool
    normalized_text: str
    error: str | None


def validate_fragments(raw_text: str) -> InputValidationResult:
    """Trim and collapse Python whitespace while preserving all other characters."""
    normalized_text = " ".join(raw_text.split())
    if not normalized_text:
        return InputValidationResult(False, "", "Please type a few words about what you want to say.")
    return InputValidationResult(True, normalized_text, None)
