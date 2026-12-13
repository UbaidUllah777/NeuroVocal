"""Integration tests for the temporary fragment-input workflow."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.input_processing import InputValidationResult


APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def app():
    return AppTest.from_file(str(APP)).run()


def check_message(app, raw):
    app.text_area(key="message_fragments").set_value(raw)
    return app.button(key="check_message").click().run()


def test_check_message_preserves_raw_input_and_validates_current_text(app):
    raw = "  Don’t bring 2 cups — wait until 7:30.  "
    app = check_message(app, raw)

    assert not app.exception
    assert app.text_area(key="message_fragments").value == raw
    assert app.session_state["fragment_validation"] == (
        raw, InputValidationResult(True, "Don’t bring 2 cups — wait until 7:30.", None)
    )
    assert [item.value for item in app.success] == ["Message is ready for future sentence suggestions."]
    assert not app.error
    assert app.button(key="generate_suggestions").disabled
    assert any(
        item.value == "Sentence options will appear here when generation is available."
        for item in app.markdown
    )
    assert not app.get("audio")


@pytest.mark.parametrize("raw", ["", " \t\r\n "])
def test_check_message_rejects_blank_input(app, raw):
    app = check_message(app, raw)

    assert not app.exception
    assert [item.value for item in app.error] == ["Please type a few words about what you want to say."]
    assert not app.success
    _, result = app.session_state["fragment_validation"]
    assert not result.is_valid
    assert result.normalized_text == ""
    assert app.button(key="generate_suggestions").disabled


@pytest.mark.parametrize("raw", ["need help", "   "])
def test_clear_resets_input_and_validation_and_allows_fresh_input(app, raw):
    app = check_message(app, raw)
    assert app.success or app.error
    assert "fragment_validation" in app.session_state

    app = app.button(key="clear_fragments").click().run()

    assert not app.exception
    assert app.text_area(key="message_fragments").value == ""
    assert "fragment_validation" not in app.session_state
    assert not app.success and not app.error
    assert not app.get("audio")

    app = check_message(app, "open the door")
    assert not app.exception
    assert app.success
    _, result = app.session_state["fragment_validation"]
    assert result.normalized_text == "open the door"


@pytest.mark.parametrize("raw", ["need help", "   "])
def test_editing_input_removes_previous_validation_feedback(app, raw):
    app = check_message(app, raw)
    assert app.success or app.error

    app = app.text_area(key="message_fragments").set_value("please wait").run()

    assert not app.exception
    assert app.text_area(key="message_fragments").value == "please wait"
    assert "fragment_validation" not in app.session_state
    assert not app.success and not app.error


def test_clear_discards_feedback_when_check_and_clear_share_a_rerun(app):
    app = check_message(app, "   ")
    assert app.error

    app.button(key="check_message").click()
    app = app.button(key="clear_fragments").click().run()

    assert not app.exception
    assert app.text_area(key="message_fragments").value == ""
    assert "fragment_validation" not in app.session_state
    assert not app.success and not app.error


def test_validation_state_is_isolated_per_guest(app):
    app = check_message(app, "need help")
    other_guest = AppTest.from_file(str(APP)).run()

    assert not app.exception and not other_guest.exception
    _, result = app.session_state["fragment_validation"]
    assert result.is_valid
    assert other_guest.text_area(key="message_fragments").value == ""
    assert "fragment_validation" not in other_guest.session_state
    assert not other_guest.success and not other_guest.error
