"""Real reference generation, reruns, and failure containment in Streamlit."""

from contextlib import contextmanager
from pathlib import Path
from time import sleep
from unittest.mock import Mock

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from src import dataset_loader, suggestion_engine
from src.suggestion_engine import SuggestionResult


APP = Path(__file__).resolve().parents[1] / "app.py"


def suggestions(app):
    """Phase 3 shows each suggestion as a tappable option button."""
    return [b.label for b in app.button if b.key and b.key.startswith("option_")]


@pytest.fixture
def app():
    return AppTest.from_file(str(APP)).run()


def submit(app, text):
    app.text_area[0].set_value(text)
    app.button(key="generate_suggestions").click().run()
    assert not app.exception and not app.get("audio")
    assert {b.label for b in app.button} - set(suggestions(app)) == {"Generate suggestions", "Clear"}
    assert not app.radio and not app.checkbox and not app.selectbox
    return suggestions(app)


@pytest.mark.parametrize("text, options", [
    ("water hot cup", ["Could I have a cup of hot water, please?", "May I have a cup of hot water?"]),
    ("close window", ["Could you close the window?", "Please close the window."]),
    ("lights not working", ["The lights are not working.", "The lights aren't functioning."]),
    ("no help now thanks", ["No, I don't need help now, thank you.",
                            "Thank you, but I don't need help at the moment."]),
])
def test_real_generation(app, text, options, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert submit(app, text) == options
    assert not app.error and not app.warning and app.text_area[0].value == text


@pytest.mark.parametrize("text, guidance", [
    ("window", "specify the action"), ("not hot water", "different temperature"),
    ("turn heat down", "rewording"), ("bring two blankets", "rewording"),
    ("don't call my sister", "rewording"),
])
def test_real_fallback_and_recovery(app, text, guidance):
    assert submit(app, "water hot cup")
    assert submit(app, text) == []
    assert guidance in app.warning[0].value and not app.error
    assert submit(app, "close window") and not app.warning


def test_reruns_and_explicit_regeneration(app, monkeypatch):
    spy = Mock(wraps=suggestion_engine.generate_suggestions)
    monkeypatch.setattr(suggestion_engine, "generate_suggestions", spy)
    first = submit(app, "water hot cup")
    app.run()
    assert suggestions(app) == first
    spy.assert_called_once()
    assert submit(app, "water hot cup") == first
    assert submit(app, " I  need help ") != first
    assert [call.args[0] for call in spy.call_args_list] == ["water hot cup", "water hot cup", "I need help"]


@pytest.mark.parametrize("failure", [
    FileNotFoundError("private/path"), dataset_loader.DatasetValidationError("private/path")
])
def test_dataset_failure_and_retry(app, monkeypatch, failure):
    assert submit(app, "water hot cup")
    with monkeypatch.context() as patch:
        patch.setattr(dataset_loader, "load_dataset", Mock(side_effect=failure))
        spy = Mock()
        patch.setattr(suggestion_engine, "generate_suggestions", spy)
        assert submit(app, "water hot cup") == []
        spy.assert_not_called()
        assert "try again" in app.error[0].value and "private" not in app.error[0].value
    assert submit(app, "water hot cup") and not app.error


@pytest.mark.parametrize("bad", [
    None, RuntimeError("private/path"),
    SuggestionResult("error", [], "private/path", 1.0),
    SuggestionResult("unknown", [], "private/path", 1.0),
    SuggestionResult("success", ["One sentence."], None, 1.0),
    SuggestionResult("success", ["One sentence.", "One sentence!"], None, 1.0),
    SuggestionResult("success", ["One sentence.", None], None, 1.0),
    SuggestionResult("success", ["One sentence.", "<script>unsafe</script>"], None, 1.0),
    SuggestionResult("success", ["One sentence.", "Second sentence."], "private/path", 1.0),
    SuggestionResult("success", ["One sentence.", "Second sentence."], None, float("nan")),
    SuggestionResult("unsupported", ["Partial option."], "private/path", 1.0),
    SuggestionResult("ambiguous", [], "", 1.0),
    SuggestionResult("ambiguous", [], "See private/path", 1.0),
    SuggestionResult("unsupported", [], "See [private](https://example.org)", 1.0),
])
def test_failure_drops_previous_batch_and_clear_resets(app, monkeypatch, bad):
    assert submit(app, "water hot cup")
    fake = Mock(side_effect=bad) if isinstance(bad, Exception) else Mock(return_value=bad)
    monkeypatch.setattr(suggestion_engine, "generate_suggestions", fake)
    assert submit(app, "water hot cup") == []
    assert len(app.error) == 1 and "try again" in app.error[0].value
    assert "private" not in app.error[0].value and not app.warning
    app.button(key="clear_fragments").click().run()
    assert not suggestions(app) and not app.error and app.text_area[0].value == ""
    assert "generation" not in app.session_state
    fake.assert_called_once()


@pytest.mark.parametrize("fail", [True, False])
def test_spinner_wraps_delayed_generation(app, monkeypatch, fail):
    events = []
    spinner = st.spinner
    real = suggestion_engine.generate_suggestions

    @contextmanager
    def tracked(*args, **kwargs):
        with spinner(*args, **kwargs):
            events.append("enter")
            try:
                yield
            finally:
                events.append("exit")

    def delayed(*args):
        events.append("engine")
        sleep(0.15)
        if fail:
            raise RuntimeError("private")
        return real(*args)

    monkeypatch.setattr(st, "spinner", tracked)
    monkeypatch.setattr(suggestion_engine, "generate_suggestions", delayed)
    options = submit(app, "water hot cup")
    assert events == ["enter", "engine", "exit"]
    assert bool(app.error) == fail and bool(options) != fail


@pytest.mark.parametrize("text,detail", [
    ("could I get 3 cups of hot water?", "3 cups of hot water"),
    ("shall we meet at the park at 9:15 pm?", "at the park at 9:15 pm"),
])
def test_measures_and_clocks(app, text, detail):
    options = submit(app, text)
    assert len(options) == 2 and all(detail in s for s in options)
    assert not app.error


@pytest.mark.parametrize("bad", [
    "Meet at 1:77.", "Meet at 13:20.", "Meet at 9:3.", "Please: help me.",
    "Give me 3cups.", "Meet at 9:15\nplease.", "<b>Meet at 3.</b>", "Meet at 3:15:10.",
])
def test_malformed_numbers(app, monkeypatch, bad):
    result = SuggestionResult("success", ["Let's meet today.", bad], None, 1.0)
    monkeypatch.setattr(suggestion_engine, "generate_suggestions", Mock(return_value=result))
    assert not submit(app, "let's meet today")
    assert app.error


def test_greeting_meets_existing_word_minimum(app):
    assert submit(app, "hello") == ["Hello there!", "Hi there!"]
    assert not app.error


@pytest.mark.parametrize("text,expected", [
    ("May I have 1 cup of water?", ["Could I have 1 cup of water, please?", "May I have 1 cup of water?"]),
    ("Could I have 1 more glass of water?",
     ["Could I have 1 more glass of water, please?", "May I have 1 more glass of water?"]),
    ("when is the test?", ["When is the test?", "When is the test scheduled?"]),
    ("what time does the bus leave?", ["What time does the bus leave?", "What time does the bus depart?"]),
])
def test_corrected_display(app, text, expected):
    assert submit(app, text) == expected
    assert not app.error and not app.warning
