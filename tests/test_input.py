"""Unit tests for whitespace-only normalization and blank-input feedback."""

import pytest

from src.input_processing import InputValidationResult, validate_fragments


@pytest.mark.parametrize(("raw", "expected"), [
    ("water hot cup", "water hot cup"),
    ("Water hot cup", "Water hot cup"),
    ("need help", "need help"),
    ("  need help  ", "need help"),
    ("need   help", "need help"),
    ("\tBring\nmy\r\ncoat\t", "Bring my coat"),
    ("no visitors", "no visitors"),
    ("want 2 cups", "want 2 cups"),
    ("don't want coffee", "don't want coffee"),
    ("I need help!", "I need help!"),
    ("  Bring\u00a0José’s   coat — at 7:30.  ", "Bring José’s coat — at 7:30."),
    ("wait 10 minutes, not 2", "wait 10 minutes, not 2"),
])
def test_valid_fragments_keep_meaningful_text(raw, expected):
    assert validate_fragments(raw) == InputValidationResult(True, expected, None)


@pytest.mark.parametrize("raw", ["", "   ", "\t\r\n", "\u00a0\u2003"])
def test_blank_fragments_get_helpful_feedback(raw):
    assert validate_fragments(raw) == InputValidationResult(
        False, "", "Please type a few words about what you want to say."
    )


def test_long_input_is_preserved():
    text = "wait 10 minutes, not 2. " * 100
    assert validate_fragments(text).normalized_text == text.rstrip()
