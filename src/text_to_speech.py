"""Approved speech: a server-side gate plus playback in the user's own browser.

`request_speech` is the only path to playback. It checks approval itself, so a
stale or forged request is refused even if the Speak button is bypassed. The
browser then speaks the approved snapshot with the Web Speech API, so audio comes
from the person's phone or computer, never from the server.
"""

from collections.abc import Callable
from dataclasses import dataclass
import json
from typing import Literal

from src.message_state import MessageState, is_approved


NOT_CONFIRMED = "Confirm your message first. Speak turns on after you confirm."
NOT_SENT = "Your message couldn't be sent to the speaker. Press Speak again."
UNAVAILABLE = ("Speech isn't available in this browser. Show your screen to the listener, "
               "or open NeuroVocal in Chrome or Safari.")
FAILED = "Your device couldn't play the message. Check the volume, then press Speak again."
BLOCKED = "The browser blocked speech. Press Speak again."


@dataclass(frozen=True)
class SpeechOutcome:
    status: Literal["sent", "rejected", "failed"]
    text: str | None
    message: str | None


def request_speech(state: MessageState, play: Callable[[str], None]) -> SpeechOutcome:
    """Hand only the exact approved snapshot to playback, or refuse."""
    if not is_approved(state):
        return SpeechOutcome("rejected", None, NOT_CONFIRMED)
    text = state.approval.text
    try:
        play(text)
    except Exception:
        # Keep device and resource details out of the guest interface.
        return SpeechOutcome("failed", None, NOT_SENT)
    return SpeechOutcome("sent", text, None)


# Runs in the browser. Ranks the device's English voices: natural or neural
# first, then premium, then enhanced, then the user's own English region.
# Novelty voices are never used. Cloud voices (localService false) send the
# message text to Google or Microsoft, so they are used only when allowed.
VOICE_PICKER_JS = r"""
function pickVoice(voices, userLang, allowNetwork) {
  const novelty = /^(albert|bad news|bahh|bells|boing|bubbles|cellos|deranged|fred|good news|hysterical|jester|junior|kathy|organ|pipe organ|ralph|superstar|trinoids|whisper|wobble|zarvox)\b/i;
  const region = String(userLang || "").replace("_", "-").toLowerCase();
  const home = region.startsWith("en") ? region : "en-us";
  let best = null;
  let bestScore = 0;
  for (const candidate of voices || []) {
    const name = String(candidate.name || "");
    const lang = String(candidate.lang || "").replace("_", "-").toLowerCase();
    if (!lang.startsWith("en") || novelty.test(name)) continue;
    if (candidate.localService === false && !allowNetwork) continue;
    let score = 1;
    if (/natural|neural/i.test(name)) score += 40;
    else if (/premium/i.test(name)) score += 30;
    else if (/enhanced/i.test(name)) score += 20;
    if (lang === home) score += 5;
    if (candidate.default) score += 1;
    if (score > bestScore) { best = candidate; bestScore = score; }
  }
  return best;
}
"""

def _js(value) -> str:
    """JSON for inline script: no character can close the script element."""
    return (json.dumps(value).replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("&", "\\u0026"))


_STYLE = """
<style>
  html, body { margin: 0; background: transparent; }
  #nv-speech {
    font: 500 1rem/1.4 "Atkinson Hyperlegible Next", "Atkinson Hyperlegible", system-ui, sans-serif;
    color: #12322f; padding: 0.7rem 0.9rem; border-radius: 0.75rem;
    background: #e3f1ee; border: 1px solid #b9dcd5;
  }
  #nv-speech[data-kind="error"] { color: #7a2e0b; background: #fdf0e3; border-color: #f0c9a4; }
</style>
"""


def client_speech_html(text: str, nonce: int, allow_network_voices: bool = False) -> str:
    """Markup that speaks `text` once in the best local voice and reports what happened."""
    return _STYLE + f"""
<div id="nv-speech" role="status" aria-live="polite" data-request="{int(nonce)}">Starting speech…</div>
<script>
{VOICE_PICKER_JS}
(() => {{
  const text = {_js(text)};
  const messages = {{
    unavailable: {_js(UNAVAILABLE)}, failed: {_js(FAILED)}, blocked: {_js(BLOCKED)}
  }};
  const box = document.getElementById("nv-speech");
  const show = (message, kind) => {{ box.textContent = message; box.dataset.kind = kind; }};
  let host = window;
  try {{ if (window.parent.speechSynthesis) host = window.parent; }} catch (error) {{}}
  const synth = host.speechSynthesis;
  const Utterance = host.SpeechSynthesisUtterance;
  if (!synth || !Utterance) {{ show(messages.unavailable, "error"); return; }}
  const allowNetwork = {_js(bool(allow_network_voices))};
  // The newest Speak request wins. An older request that is still loading
  // voices, or whose status box a rerun removed, must never speak.
  const request = {int(nonce)};
  host.__nvLatest = request;
  const current = () => host.__nvLatest === request && box.isConnected !== false;
  const loadVoices = () => new Promise((resolve) => {{
    const ready = synth.getVoices();
    if (ready.length) {{ resolve(ready); return; }}
    let done = false;
    const finish = () => {{ if (!done) {{ done = true; resolve(synth.getVoices()); }} }};
    if (synth.addEventListener) synth.addEventListener("voiceschanged", finish, {{ once: true }});
    setTimeout(finish, 1000);
  }});
  loadVoices().then((voices) => {{
    if (!current()) return;
    const chosen = pickVoice(voices, navigator.language, allowNetwork);
    let started = false;
    let settle;
    const finished = new Promise((resolve) => {{ settle = resolve; }});
    const utterance = new Utterance(text);
    if (chosen) {{ utterance.voice = chosen; utterance.lang = chosen.lang; }} else {{ utterance.lang = "en"; }}
    utterance.rate = 0.95;
    utterance.onstart = () => {{ started = true; show("Speaking your message…", "busy"); }};
    utterance.onend = () => {{
      settle();
      show(chosen ? "Spoken aloud. Voice: " + chosen.name + "." : "Spoken aloud.", "done");
    }};
    utterance.onerror = (event) => {{
      settle();
      if (event.error === "interrupted" || event.error === "canceled") return;
      show(event.error === "not-allowed" ? messages.blocked : messages.failed, "error");
    }};
    const begin = () => {{
      if (!current()) return;
      host.__nvActive = finished;
      finished.then(() => {{ if (host.__nvActive === finished) host.__nvActive = null; }});
      synth.speak(utterance);
      // Chrome can accept an utterance and never start it. Report that
      // instead of leaving "Starting speech…" on screen.
      setTimeout(() => {{
        if (!started && current()) {{ synth.cancel(); show(messages.failed, "error"); }}
      }}, 4000);
    }};
    // Cancel only an earlier NeuroVocal message, never the silent primer.
    // Chrome drops a speak() that immediately follows cancel(), so wait until
    // the cancelled message reports its end before speaking.
    const previous = host.__nvActive;
    if (previous) {{
      synth.cancel();
      Promise.race([previous, new Promise((resolve) => setTimeout(resolve, 600))]).then(begin);
    }} else {{
      begin();
    }}
  }});
}})();
</script>
"""


def speech_unlock_html(button_key: str) -> str:
    """Silently prime speech inside the first Speak tap, as iOS Safari requires a gesture."""
    selector = _js(f".st-key-{button_key} button")
    return f"""
<script>
(() => {{
  let host;
  try {{ host = window.parent; host.document; }} catch (error) {{ return; }}
  if (!host.speechSynthesis || host.__neurovocalUnlock) return;
  host.__neurovocalUnlock = true;
  host.document.addEventListener("click", (event) => {{
    if (!event.target.closest || !event.target.closest({selector})) return;
    // One gesture-started utterance unlocks speech for the page. Priming on
    // every tap would delay each message and collide with playback.
    if (host.__neurovocalPrimed) return;
    host.__neurovocalPrimed = true;
    const primer = new host.SpeechSynthesisUtterance(" ");
    primer.volume = 0;
    host.speechSynthesis.speak(primer);
  }}, true);
}})();
</script>
"""
