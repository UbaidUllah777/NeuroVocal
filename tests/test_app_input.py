"""Guest input validation and committed widget state at the generation boundary."""

from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from src import input_processing, suggestion_engine


APP = Path(__file__).resolve().parents[1] / "app.py"


def suggestions(app):
    """Phase 3 shows each suggestion as a tappable option button."""
    return [b.label for b in app.button if b.key and b.key.startswith("option_")]


@pytest.fixture
def engine(monkeypatch):
    spy = Mock(wraps=suggestion_engine.generate_suggestions)
    monkeypatch.setattr(suggestion_engine, "generate_suggestions", spy)
    return spy


@pytest.fixture
def app(engine):
    screen = AppTest.from_file(str(APP)).run()
    engine.assert_not_called()
    return screen


def generate(app, raw):
    app.text_area(key="message_fragments").set_value(raw)
    return app.button(key="generate_suggestions").click().run()


def test_generate_preserves_raw_input_and_validates_current_text(app, engine, monkeypatch):
    validator = Mock(wraps=input_processing.validate_fragments)
    monkeypatch.setattr(input_processing, "validate_fragments", validator)
    raw = "  Don’t bring 2 cups — wait until 7:30.  "
    generate(app, raw)
    validator.assert_called_once_with(raw)
    assert not app.exception and app.warning and not suggestions(app) and not app.error
    assert app.text_area[0].value == raw
    assert engine.call_args.args[0] == "Don’t bring 2 cups — wait until 7:30."
    generate(app, " water  hot\n cup ")
    assert validator.call_count == engine.call_count == 2
    assert engine.call_args.args[0] == "water hot cup"
    assert len(engine.call_args.args[1]) == 106
    assert len(suggestions(app)) == 2 and not app.warning and not app.get("audio")


@pytest.mark.parametrize("raw", ["", " \t\r\n "])
def test_generate_rejects_blank_input(app, engine, raw):
    assert not app.button(key="generate_suggestions").disabled
    generate(app, raw)
    assert not app.exception and not suggestions(app) and not app.warning
    assert [item.value for item in app.error] == ["Please type a few words about what you want to say."]
    assert app.text_area[0].value == raw
    engine.assert_not_called()
    generate(app, "need help")
    engine.assert_called_once()
    assert not app.error and len(suggestions(app)) == 2


@pytest.mark.parametrize("raw", ["need help", "   ", "window", "polish telescope"])
def test_clear_resets_input_and_feedback_and_allows_fresh_input(app, engine, raw):
    generate(app, raw)
    assert suggestions(app) or app.error or app.warning
    calls = engine.call_count
    app.button(key="clear_fragments").click().run()
    assert not app.exception and app.text_area[0].value == ""
    assert "generation" not in app.session_state
    assert not suggestions(app) and not app.error and not app.warning and not app.get("audio")
    assert engine.call_count == calls
    generate(app, "close window please")
    assert engine.call_args.args[0] == "close window please"
    assert len(suggestions(app)) == 2


@pytest.mark.parametrize("raw", ["need help", "   ", "window", "polish telescope"])
def test_editing_input_removes_previous_feedback(app, engine, raw):
    generate(app, raw)
    assert suggestions(app) or app.error or app.warning
    calls = engine.call_count
    app.text_area[0].set_value("please wait").run()
    assert not app.exception and app.text_area[0].value == "please wait"
    assert "generation" not in app.session_state
    assert not suggestions(app) and not app.error and not app.warning
    assert engine.call_count == calls


@pytest.mark.parametrize("raw", ["   ", "need help"])
def test_clear_wins_when_generate_and_clear_share_a_rerun(app, engine, raw):
    generate(app, raw)
    calls = engine.call_count
    app.button(key="generate_suggestions").click()
    app.button(key="clear_fragments").click().run()
    assert not app.exception and app.text_area[0].value == ""
    assert "generation" not in app.session_state
    assert not suggestions(app) and not app.error and not app.warning
    assert engine.call_count == calls


def test_generation_state_is_isolated_per_guest(app):
    generate(app, "need help")
    other = AppTest.from_file(str(APP)).run()
    assert not app.exception and not other.exception
    assert app.session_state["generation"][0] == "need help"
    assert other.text_area[0].value == "" and "generation" not in other.session_state
    assert not suggestions(other) and not other.error and not other.warning
    generate(other, "water hot cup")
    app.run()
    assert suggestions(app)[0] == "I need help."
    assert "hot water" in suggestions(other)[0]
