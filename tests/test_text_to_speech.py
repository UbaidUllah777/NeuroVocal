"""The speech execution path independently enforces approval before playback."""

import json
from unittest.mock import Mock

import pytest

from src import message_state as ms
from src import text_to_speech as tts


def approved(text="Could I have a cup of warm water, please?"):
    started = ms.generation_started(ms.initial())
    state = ms.select(ms.suggestions_ready(started, started.revision, ("A b.", "C d.")), 0)
    state, error = ms.confirm(ms.edit(state, text))
    assert error is None
    return state


def test_approved_message_is_sent_to_playback_exactly_once():  # AT-13 (server side)
    play = Mock()
    outcome = tts.request_speech(approved("I'd like warm water."), play)
    play.assert_called_once_with("I'd like warm water.")
    assert outcome.status == "sent" and outcome.text == "I'd like warm water."
    assert outcome.message is None


def test_unconfirmed_message_is_rejected_without_playback():  # AT-11
    play = Mock()
    started = ms.generation_started(ms.initial())
    selected = ms.select(ms.suggestions_ready(started, started.revision, ("A b.", "C d.")), 0)
    outcome = tts.request_speech(selected, play)
    play.assert_not_called()
    assert outcome.status == "rejected" and outcome.text is None and outcome.message


@pytest.mark.parametrize("tamper", [
    lambda s: ms.replace(s, revision=s.revision + 1),                       # stale revision
    lambda s: ms.replace(s, text=s.text + " now"),                          # mismatched text
    lambda s: ms.replace(s, approval=ms.Approval("Other.", s.revision)),    # forged snapshot
    lambda s: ms.edit(s, s.text + " now"),                                  # real edit
    ms.reset,
])
def test_stale_or_mismatched_approval_never_reaches_playback(tamper):  # AT-27
    play = Mock()
    outcome = tts.request_speech(tamper(approved()), play)
    play.assert_not_called()
    assert outcome.status == "rejected"


def test_playback_failure_returns_guidance_instead_of_raising():  # AT-18 (server side)
    outcome = tts.request_speech(approved(), Mock(side_effect=RuntimeError("device/path")))
    assert outcome.status == "failed" and outcome.message
    assert "device/path" not in outcome.message


# Client playback markup (Web Speech API in the user's own browser)

def test_client_script_speaks_exact_text_through_web_speech():
    text = "Could I have a cup of warm water, please?"
    html = tts.client_speech_html(text, nonce=7)
    assert json.dumps(text) in html
    assert "speechSynthesis" in html and "SpeechSynthesisUtterance" in html


@pytest.mark.parametrize("text", ["</script><script>alert(1)</script>", "a<!--b", "x & y"])
def test_client_script_cannot_be_broken_out_of(text):
    html = tts.client_speech_html(text, nonce=1)
    script = html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
    assert "<" not in script.replace("\\u003c", "")


def test_client_script_explains_unavailable_or_failed_speech():  # AT-18 (client side)
    html = tts.client_speech_html("Hello there.", nonce=1)
    assert tts.UNAVAILABLE in html and tts.FAILED in html


def test_each_request_renders_distinct_markup_so_repeat_speak_replays():
    assert tts.client_speech_html("Hi there.", 1) != tts.client_speech_html("Hi there.", 2)


def test_unlock_primes_speech_silently_only_from_the_speak_tap():
    """iOS Safari needs speech started inside a user gesture; prime it with silence."""
    html = tts.speech_unlock_html("speak_message")
    assert ".st-key-speak_message" in html and "volume = 0" in html
    assert html.index("if (!target.closest?.(") < html.index("speak(primer)")


# Voice choice: prefer the most natural English voice the device offers.
# The ranking runs in the browser, so these tests execute the real JavaScript.

import shutil
import subprocess

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node.js runs the browser voice picker")


def voice(name, lang="en-US", local=True, default=False):
    return {"name": name, "lang": lang, "localService": local, "default": default}


def pick(voices, user_lang="en-US", allow_network=False):
    script = (tts.VOICE_PICKER_JS
              + f"\nconst v = pickVoice({json.dumps(voices)}, {json.dumps(user_lang)}, "
              + f"{json.dumps(allow_network)});\nprocess.stdout.write(JSON.stringify(v && v.name));")
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, timeout=20, check=True)
    return json.loads(out.stdout)


@needs_node
def test_premium_beats_enhanced_beats_plain():
    voices = [voice("Samantha", default=True), voice("Ava (Enhanced)"), voice("Zoe (Premium)")]
    assert pick(voices) == "Zoe (Premium)"
    assert pick(voices[:2]) == "Ava (Enhanced)"


@needs_node
def test_novelty_voices_are_never_chosen():
    voices = [voice("Albert"), voice("Bad News"), voice("Zarvox"), voice("Fred")]
    assert pick(voices + [voice("Samantha")]) == "Samantha"
    assert pick(voices[:3]) is None  # fall back to the browser default


@needs_node
def test_only_english_voices_are_considered():
    assert pick([voice("Amélie (Premium)", "fr-CA"), voice("Karen", "en-AU")]) == "Karen"
    assert pick([voice("Anna (Premium)", "de-DE")]) is None


@needs_node
def test_android_style_language_tags_are_accepted():
    assert pick([voice("English United States", "en_US")]) == "English United States"


@needs_node
def test_users_own_english_region_breaks_ties():
    voices = [voice("Ava (Enhanced)", "en-US"), voice("Daniel (Enhanced)", "en-GB")]
    assert pick(voices, "en-GB") == "Daniel (Enhanced)"
    assert pick(voices, "en-US") == "Ava (Enhanced)"


@needs_node
def test_cloud_voices_are_excluded_unless_allowed():
    """Network voices send the message text to Google or Microsoft."""
    voices = [voice("Microsoft Aria Online (Natural) - English (United States)", local=False),
              voice("Google US English", local=False), voice("Microsoft Zira")]
    assert pick(voices) == "Microsoft Zira"
    assert pick(voices, allow_network=True).startswith("Microsoft Aria Online (Natural)")


@needs_node
def test_no_voices_returns_no_candidate():
    assert pick([]) is None


def test_speech_markup_uses_the_picker_and_keeps_cloud_voices_off_by_default():
    html = tts.client_speech_html("Hello there.", nonce=1)
    assert "function pickVoice" in html and "voiceschanged" in html
    assert "const allowNetwork = false;" in html
    assert "const allowNetwork = true;" in tts.client_speech_html("Hi.", 1, allow_network_voices=True)
