"""Phase 3 journey in the real Streamlit app: select, edit, confirm and speak.

Speech plays in the browser, so these tests inspect the rendered playback
markup. Device audio is a manual check (AT-13).
"""

import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from src import suggestion_engine
from src.suggestion_engine import SuggestionResult


APP = Path(__file__).resolve().parents[1] / "app.py"
HOT = ["Could I have a cup of hot water, please?", "May I have a cup of hot water?"]
WARM = "Could I have a cup of warm water, please?"


@pytest.fixture
def app():
    app = AppTest.from_file(str(APP)).run()
    app.text_area(key="message_fragments").set_value("water hot cup")
    app.button(key="generate_suggestions").click().run()
    assert not app.exception
    return app


def options(app):
    return [b for b in app.button if b.key and b.key.startswith("option_")]


def editor(app):
    found = [t for t in app.text_area if t.key == "final_message"]
    return found[0] if found else None


def speak_button(app):
    found = [b for b in app.button if b.key == "speak_message"]
    return found[0] if found else None


def playbacks(app):
    return [h.proto.body for h in app.get("html") if 'id="nv-speech"' in h.proto.body]


def select(app, index):
    app.button(key=f"option_{index}").click().run()
    assert not app.exception
    return app


def confirm(app):
    app.button(key="confirm_message").click().run()
    assert not app.exception
    return app


def speak(app):
    app.button(key="speak_message").click().run()
    assert not app.exception
    return app


def confirmed(app, text=None):
    select(app, 0)
    if text is not None:
        editor(app).set_value(text).run()
    return confirm(app)


def test_success_offers_each_option_as_a_tappable_button(app):
    assert [b.label for b in options(app)] == HOT
    assert all(b.proto.type == "secondary" for b in options(app))
    assert editor(app) is None and speak_button(app) is None


def test_one_tap_highlights_option_and_fills_editor(app):  # AT-09
    select(app, 1)
    assert [b.proto.type for b in options(app)] == ["secondary", "primary"]
    assert editor(app).value == HOT[1]


def test_option_touch_targets_are_at_least_48px(app):  # AT-28 (styles; verify on device)
    styles = " ".join(h.proto.body for h in app.get("html"))
    assert '[class*="st-key-option_"] button' in styles and "min-height: 3.5rem" in styles


def test_speak_is_unavailable_and_silent_before_confirmation(app):  # AT-11
    select(app, 0)
    assert speak_button(app).disabled
    assert not playbacks(app)


def test_confirm_binds_edited_text_silently_and_enables_speak(app):  # AT-10, AT-12, AT-26
    confirmed(app, WARM)
    assert editor(app).value == WARM
    assert not speak_button(app).disabled
    assert not playbacks(app)
    assert any(t.value == WARM for t in app.text)


def test_speak_plays_exactly_the_approved_text_once(app):  # AT-13 (server side)
    speak(confirmed(app, WARM))
    [markup] = playbacks(app)
    assert json.dumps(WARM) in markup
    app.run()
    assert not playbacks(app)


def test_speaking_again_renders_a_fresh_request(app):
    first = playbacks(speak(confirmed(app)))
    second = playbacks(speak(app))
    assert first and second and first != second


def test_editing_after_confirmation_disables_speak(app):  # AT-14
    confirmed(app)
    editor(app).set_value(WARM).run()
    assert speak_button(app).disabled and editor(app).value == WARM


def test_selecting_another_option_after_confirmation_disables_speak(app):  # AT-15
    select(confirmed(app), 1)
    assert editor(app).value == HOT[1] and speak_button(app).disabled


def test_changing_fragments_revokes_approval_and_clears_options(app):  # AT-16
    confirmed(app)
    app.text_area(key="message_fragments").set_value("close window").run()
    assert not options(app) and editor(app) is None and speak_button(app) is None


@pytest.mark.parametrize("blank", ["", "   ", "\n\t"])
def test_blank_final_text_cannot_be_confirmed(app, blank):  # AT-17
    select(app, 0)
    editor(app).set_value(blank).run()
    confirm(app)
    assert speak_button(app).disabled
    assert app.warning and "before confirming" in app.warning[0].value


def test_clear_after_approval_resets_everything(app):  # AT-23
    confirmed(app)
    app.button(key="clear_fragments").click().run()
    assert app.text_area(key="message_fragments").value == ""
    assert not options(app) and editor(app) is None and speak_button(app) is None


def test_regenerating_same_options_requires_new_selection_and_approval(app):  # AT-24
    confirmed(app)
    app.button(key="generate_suggestions").click().run()
    assert [b.label for b in options(app)] == HOT
    assert all(b.proto.type == "secondary" for b in options(app))
    assert editor(app) is None and speak_button(app) is None


def test_failed_regeneration_after_approval_leaves_nothing_to_speak(app, monkeypatch):  # AT-24
    confirmed(app)
    monkeypatch.setattr(suggestion_engine, "generate_suggestions",
                        Mock(return_value=SuggestionResult("error", [], "Try again.", 1.0)))
    app.button(key="generate_suggestions").click().run()
    assert app.error and not options(app) and speak_button(app) is None


def test_restoring_formerly_approved_text_needs_fresh_confirmation(app):  # AT-25
    confirmed(app)
    editor(app).set_value(WARM).run()
    editor(app).set_value(HOT[0]).run()
    assert speak_button(app).disabled


def test_pending_edit_with_speak_in_same_action_is_refused(app):  # AT-27 (app)
    confirmed(app)
    editor(app).set_value(WARM)
    speak(app)
    assert not playbacks(app)
    assert speak_button(app).disabled
    assert app.warning and "Confirm your message first" in app.warning[0].value


def test_pending_edit_with_confirm_in_same_action_confirms_new_text(app):
    select(app, 0)
    editor(app).set_value(WARM)
    confirm(app)
    assert not speak_button(app).disabled
    assert json.dumps(WARM) in playbacks(speak(app))[0]


def test_pending_fragment_change_with_option_tap_selects_nothing(app):
    app.text_area(key="message_fragments").set_value("close window")
    app.button(key="option_0").click().run()
    assert not app.exception
    assert not options(app) and editor(app) is None


def test_user_edit_survives_unrelated_reruns(app):
    select(app, 0)
    editor(app).set_value(WARM).run()
    app.run()
    assert editor(app).value == WARM


def selection_announcements(app):
    return [m.value for m in app.markdown if "nv-sr-only" in m.value]


def test_selection_is_announced_to_screen_readers(app):  # AT-09 accessibility
    assert not selection_announcements(app)
    select(app, 1)
    [announcement] = selection_announcements(app)
    assert 'role="status"' in announcement and f"Selected: {HOT[1]}" in announcement
    select(app, 0)
    assert f"Selected: {HOT[0]}" in selection_announcements(app)[0]


def test_screen_reader_text_is_visually_hidden_not_removed(app):
    styles = " ".join(h.proto.body for h in app.get("html"))
    assert ".nv-sr-only" in styles and "clip-path: inset(50%)" in styles


def test_reconfirmation_renews_id_even_when_wording_is_identical(app):
    confirmed(app)
    first = app.session_state["approval_id"]
    assert first.startswith(str(app.session_state["message"].revision) + "-")
    confirm(app)
    second = app.session_state["approval_id"]
    assert first != second
    [markup] = playbacks(speak(app))
    assert second in markup and first not in markup
    assert 'const fragments = "water hot cup"' in markup
