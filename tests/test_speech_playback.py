"""Browser playback reliability: the real speech script against a Chrome-like engine.

tests/js/speech_harness.mjs reproduces behaviour seen in instrumented Chrome. A
speak() made right after cancelling an utterance that is still playing is silently
dropped. Each Speak tap is followed about 40 ms later by the rerun that delivers
the playback script.
"""

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from src import text_to_speech as tts


NODE = shutil.which("node")
HARNESS = Path(__file__).resolve().parent / "js" / "speech_harness.mjs"
pytestmark = pytest.mark.skipif(NODE is None, reason="Node.js runs the browser speech script")

TEXTS = {1: "First message.", 2: "Second message.", 3: "Third message."}
TAP = [["tap"], ["advance", 40]]


def play(steps, voices_delay=None, engine="chrome", voices=None):
    payload = {
        "playbacks": {str(n): tts.client_speech_html(text, n, approval_id=str(n),
                                                   fragments="water")
                      for n, text in TEXTS.items()},
        "unlock": tts.speech_unlock_html("speak_message", "1"),
        "approvals": {str(n): tts.speech_unlock_html("speak_message", str(n)) for n in TEXTS},
        "texts": TEXTS,
        "voices": voices,
        "steps": steps,
        "voicesDelay": voices_delay,
        "engine": engine,
    }
    out = subprocess.run([NODE, str(HARNESS)], input=json.dumps(payload), capture_output=True,
                         text=True, timeout=30, check=True)
    return json.loads(out.stdout)


def test_first_tap_waits_for_silent_primer():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 10_000]])
    assert result["spoken"] == ["First message."]
    assert result["dispatched"] == ["Samantha"]
    assert result["statuses"]["1"].startswith("Spoken aloud")


def test_every_tap_in_a_row_speaks():  # reported: silence until Speak is pressed again
    steps = [["install_unlock"]]
    for nonce in (1, 2, 3):
        steps += [["approve", nonce], *TAP, ["run", nonce], ["advance", 4_000]]
    result = play(steps)
    assert result["spoken"] == ["First message.", "Second message.", "Third message."]


def test_primer_runs_only_on_the_first_tap():
    steps = [["install_unlock"], *TAP, ["run", 1], ["advance", 4_000], ["approve", 2], *TAP, ["run", 2], ["advance", 4_000]]
    assert play(steps)["primers"] == 1


def test_speak_while_speaking_restarts_with_the_newest_request():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 1_500],
                   ["approve", 2], *TAP, ["run", 2], ["advance", 10_000]])
    assert result["spoken"] == ["First message.", "Second message."]
    assert result["statuses"]["2"].startswith("Spoken aloud")


def test_quick_double_tap_before_speech_starts_speaks_once():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 300],
                   ["approve", 2], *TAP, ["run", 2], ["advance", 10_000]])
    assert result["spoken"] == ["Second message."]


def test_request_superseded_while_voices_load_never_speaks():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 800], ["approve", 2], *TAP, ["run", 2], ["advance", 10_000]], voices_delay=1100)
    assert result["spoken"] == ["Second message."]


def test_request_removed_by_a_rerun_never_speaks():
    """For example, the user edits the message while the browser is still loading voices."""
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 800], ["rerun_without_playback"], ["advance", 10_000]],
                  voices_delay=1100)
    assert result["spoken"] == []


def test_speech_that_never_starts_reports_failure_instead_of_hanging():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 10_000]], engine="dropAll")
    assert result["spoken"] == []
    assert result["statuses"]["1"] == tts.FAILED


@pytest.mark.parametrize("action", [
    ["edit", "Pending"], ["fragments", "different"], ["click", "clear_fragments"],
    ["click", "generate_suggestions"], ["click", "option_"], ["rerun_without_playback"],
])
@pytest.mark.parametrize("delay", [100, 1050])
def test_invalidation_during_primer_or_engine_queue(action, delay):
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", delay],
                   action, ["advance", 6000]], engine="slow")
    assert result["spoken"] == []
    assert len(result["dispatched"]) == int(delay == 1050)


def test_restored_text_needs_a_fresh_confirmation():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 800],
                   ["edit", "change"], ["edit", TEXTS[1]], ["install_unlock"], *TAP,
                   ["run", 1], ["advance", 6000]], voices_delay=1200)
    assert result["dispatched"] == []


def test_delayed_response_after_new_approval_is_rejected():
    result = play([["install_unlock"], *TAP, ["approve", 2], ["run", 1], ["advance", 6000]])
    assert result["dispatched"] == []


def test_editor_checked_even_without_input_event():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 800],
                   ["silent_edit", "replacement"], ["advance", 5000]], voices_delay=1200)
    assert result["dispatched"] == []


@pytest.mark.parametrize("voices", [
    [], [{"name": "Online", "lang": "en-US", "localService": False}],
    [{"name": "Unknown", "lang": "en-US"}],
    [{"name": "French", "lang": "fr", "localService": True}],
])
def test_no_verified_local_english_voice_never_dispatches(voices):
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 6000]], voices=voices)
    assert result["dispatched"] == []
    assert result["statuses"]["1"] == tts.NO_LOCAL


def test_voice_disappears_during_primer():
    result = play([["install_unlock"], *TAP, ["run", 1], ["voices", []], ["advance", 6000]])
    assert result["dispatched"] == []


@pytest.mark.parametrize("engine, expected", [("blocked", tts.BLOCKED), ("throw", tts.FAILED)])
def test_device_error_is_not_overwritten_by_timeout(engine, expected):
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 6000]], engine=engine)
    assert result["statuses"]["1"] == expected


def test_missing_synthesis_api():
    result = play([["install_unlock"], ["unavailable"], *TAP, ["run", 1], ["advance", 6000]])
    assert result["statuses"]["1"] == tts.UNAVAILABLE


def test_local_voice_removed_while_already_queued():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 1050],
                   ["voices", []], ["advance", 5000]], engine="slow")
    assert result["dispatched"] == ["Samantha"]
    assert result["spoken"] == []
    assert result["statuses"]["1"] == tts.NO_LOCAL


def test_no_tap_no_message_even_with_valid_approval():
    result = play([["install_unlock"], ["run", 1], ["advance", 6000]])
    assert result["dispatched"] == []


def test_new_tap_can_replay_same_approved_message():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 3500],
                   *TAP, ["run", 1], ["advance", 3500]])
    assert result["spoken"] == [TEXTS[1], TEXTS[1]]


def test_edit_and_restore_while_confirm_response_is_pending():
    result = play([["install_unlock"], ["click", "confirm_message"], ["edit", "change"],
                   ["edit", TEXTS[2]], ["approve", 2], *TAP, ["run", 2], ["advance", 6000]])
    assert result["dispatched"] == []


def test_reconfirm_after_dirty_edit_restores_speech():
    result = play([["install_unlock"], ["edit", TEXTS[2]], ["click", "confirm_message"],
                   ["approve", 2], *TAP, ["run", 2], ["advance", 6000]])
    assert result["spoken"] == [TEXTS[2]]


@pytest.mark.parametrize("engine", ["coldPrimer", "brokenPrimer"])
def test_first_tap_speaks_even_when_the_silent_primer_is_late_or_fails(engine):
    """Reported: the first Speak fails and the second works. A cold speech engine takes over 1.5 s."""
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 10_000]], engine=engine)
    assert result["spoken"] == ["First message."]
    assert result["statuses"]["1"].startswith("Spoken aloud")


def test_edit_while_queued_behind_a_late_primer_is_never_spoken():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 1_700],
                   ["edit", "Pending"], ["advance", 10_000]], engine="coldPrimer")
    assert result["dispatched"] == ["Samantha"]
    assert result["spoken"] == []


@pytest.mark.parametrize("key", ["confirm_message", "clear_fragments", "generate_suggestions", "option_"])
def test_only_the_speak_tap_touches_the_speech_engine(key):
    result = play([["install_unlock"], ["click", key], ["advance", 5_000]])
    assert result["primers"] == 0 and result["dispatched"] == []


@pytest.mark.parametrize("edits", [
    [["edit", "First message.x"], ["edit", TEXTS[1]]],
    [["fragments", "waterx"], ["fragments", "water"]],
])
def test_undone_typo_shows_that_the_message_needs_confirming_again(edits):
    """The server sees no change, so the browser must show that Speak is off."""
    result = play([["install_unlock"], *edits])
    assert result["stale"] and result["speakLooksDisabled"]
    assert result["guard"] == tts.CHANGED
    assert "Confirm" in tts.CHANGED


def test_confirming_again_clears_the_changed_warning():
    result = play([["install_unlock"], ["edit", TEXTS[2]], ["click", "confirm_message"], ["approve", 2]])
    assert not result["stale"] and not result["speakLooksDisabled"]
    assert result["guard"] == ""


def test_edit_while_confirm_is_pending_keeps_the_warning():
    result = play([["install_unlock"], ["click", "confirm_message"], ["edit", "change"], ["approve", 2]])
    assert result["stale"] and result["guard"] == tts.CHANGED


def test_reconfirming_unchanged_text_does_not_claim_it_changed():
    result = play([["install_unlock"], ["click", "confirm_message"]])
    assert not result["stale"] and result["guard"] == ""


def test_speak_tapped_before_the_confirm_response_does_not_spoil_the_new_approval():
    result = play([["install_unlock"], ["edit", TEXTS[2]], ["click", "confirm_message"], ["tap"],
                   ["approve", 2], *TAP, ["run", 2], ["advance", 6_000]])
    assert result["spoken"] == [TEXTS[2]]


def test_tapping_the_selected_option_again_keeps_approval():  # AT-15: the server keeps it too
    result = play([["install_unlock"], ["click_selected_option"], *TAP, ["run", 1], ["advance", 6_000]])
    assert not result["stale"]
    assert result["spoken"] == [TEXTS[1]]
