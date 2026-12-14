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


def play(steps, voices_delay=None, engine="chrome"):
    payload = {
        "playbacks": {str(n): tts.client_speech_html(text, n) for n, text in TEXTS.items()},
        "unlock": tts.speech_unlock_html("speak_message"),
        "steps": steps,
        "voicesDelay": voices_delay,
        "engine": engine,
    }
    out = subprocess.run([NODE, str(HARNESS)], input=json.dumps(payload), capture_output=True,
                         text=True, timeout=30, check=True)
    return json.loads(out.stdout)


def test_first_tap_speaks_while_the_silent_primer_is_still_playing():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 10_000]])
    assert result["spoken"] == ["First message."]
    assert result["statuses"]["1"].startswith("Spoken aloud")


def test_every_tap_in_a_row_speaks():  # reported: silence until Speak is pressed again
    steps = [["install_unlock"]]
    for nonce in (1, 2, 3):
        steps += [*TAP, ["run", nonce], ["advance", 4_000]]
    result = play(steps)
    assert result["spoken"] == ["First message.", "Second message.", "Third message."]


def test_primer_runs_only_on_the_first_tap():
    steps = [["install_unlock"], *TAP, ["run", 1], ["advance", 4_000], *TAP, ["run", 2], ["advance", 4_000]]
    assert play(steps)["primers"] == 1


def test_speak_while_speaking_restarts_with_the_newest_request():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 1_500],
                   *TAP, ["run", 2], ["advance", 10_000]])
    assert result["spoken"] == ["First message.", "Second message."]
    assert result["statuses"]["2"].startswith("Spoken aloud")


def test_quick_double_tap_before_speech_starts_speaks_once():
    result = play([["install_unlock"], *TAP, ["run", 1], ["advance", 300],
                   *TAP, ["run", 2], ["advance", 10_000]])
    assert result["spoken"] == ["Second message."]


def test_request_superseded_while_voices_load_never_speaks():
    result = play([["run", 1], ["advance", 100], ["run", 2], ["advance", 10_000]], voices_delay=500)
    assert result["spoken"] == ["Second message."]


def test_request_removed_by_a_rerun_never_speaks():
    """For example, the user edits the message while the browser is still loading voices."""
    result = play([["run", 1], ["advance", 100], ["rerun_without_playback"], ["advance", 10_000]],
                  voices_delay=500)
    assert result["spoken"] == []


def test_speech_that_never_starts_reports_failure_instead_of_hanging():
    result = play([["run", 1], ["advance", 10_000]], engine="dropAll")
    assert result["spoken"] == []
    assert result["statuses"]["1"] == tts.FAILED
