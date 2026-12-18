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
NO_LOCAL = "No local English voice is available. Install an English voice on your device and try again."
BLOCKED = "The browser blocked speech. Press Speak again."
CHANGED = "Message changed. Confirm it again before speaking."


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
    if (candidate.localService !== true && !allowNetwork) continue;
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


def speech_unlock_html(button_key: str, approval_id: str | None = None) -> str:
    """Install one capture listener per page. A revoked approval stays revoked across reruns."""
    selector = _js(f".st-key-{button_key} button")
    return f"""
<div id="nv-guard" role="status" aria-live="polite"></div>
<script>
(() => {{
  const host = window;
  const id = {_js(approval_id)};
  const guard = host.__nvGuard ??= {{ id: null, dirty: true }};
  // The server cannot see an edit that was typed and undone, so it still shows
  // the message as confirmed. Mark it here so the page never offers a dead Speak.
  const sync = () => {{
    const stale = guard.dirty && Boolean(guard.id);
    document.body.toggleAttribute("data-nv-stale", stale);
    const button = document.querySelector({selector});
    if (stale) button?.setAttribute("aria-disabled", "true");
    else button?.removeAttribute("aria-disabled");
    const status = document.getElementById("nv-guard");
    if (status) status.textContent = stale ? {_js(CHANGED)} : "";
  }};
  if (guard.id !== id) {{
    guard.stop?.();
    guard.id = id;
    // A late confirmation response cannot erase an edit made after the tap.
    guard.dirty = !id || guard.changedDuringConfirm === true;
    if (id) guard.confirming = false;
    guard.tap = null;
    sync();
  }}
  if (guard.installed) return;
  guard.installed = true;
  const revoke = (message) => {{
    guard.dirty = true;
    guard.tap = null;
    guard.stop?.(message);
  }};
  const invalidate = () => {{
    if (guard.confirming) guard.changedDuringConfirm = true;
    revoke({_js(CHANGED)});
    sync();
  }};
  document.addEventListener("input", (event) => {{
    if (event.target.closest?.(".st-key-final_message, .st-key-message_fragments")) invalidate();
  }}, true);
  document.addEventListener("click", (event) => {{
    const target = event.target;
    if (target.closest?.(".st-key-confirm_message")) {{
      revoke();  // Hold speech until the new approval arrives. The words did not change.
      guard.confirming = true;
      guard.changedDuringConfirm = false;
      return;
    }}
    const option = target.closest?.("[class*='st-key-option_']");
    if (option || target.closest?.(".st-key-clear_fragments, .st-key-generate_suggestions")) {{
      // Tapping the selected option again changes nothing, here or on the server.
      if (!option?.querySelector('[data-testid="stBaseButton-primary"]')) invalidate();
      return;
    }}
    if (!target.closest?.({selector})) return;
    if (guard.dirty || !guard.id) {{
      event.preventDefault();
      event.stopImmediatePropagation();
      return;
    }}
    guard.tap = guard.id;
    if (!host.speechSynthesis || !host.SpeechSynthesisUtterance || guard.primed) return;
    // Give the silent iOS gesture primer time to finish, but never depend on it.
    // A cold speech engine can take longer than this.
    guard.primed = true;
    guard.primer = new Promise((resolve) => {{
      const primer = new host.SpeechSynthesisUtterance(" ");
      primer.volume = 0;
      primer.onend = primer.onerror = resolve;
      try {{ host.speechSynthesis.speak(primer); }} catch {{ resolve(); }}
      setTimeout(resolve, 1500);
    }}).then(() => {{ guard.primer = null; }});
  }}, true);
}})();
</script>
"""


def client_speech_html(text: str, nonce: int, allow_network_voices: bool = False, *,
                       approval_id: str | None = None, fragments: str = "") -> str:
    """Require a live approval, matching inputs and a fresh Speak tap before dispatch."""
    return _STYLE + f"""
<div id="nv-speech" role="status" aria-live="polite" data-request="{int(nonce)}">Starting speech…</div>
<script>
(async () => {{
  {VOICE_PICKER_JS}
  const text = {_js(text)};
  const id = {_js(approval_id)};
  const fragments = {_js(fragments)};
  const allowNetwork = {_js(bool(allow_network_voices))};
  const guard = window.__nvGuard;
  const synth = window.speechSynthesis;
  const box = document.getElementById("nv-speech");
  const show = (message, kind = "error") => {{
    box.textContent = message;
    box.dataset.kind = kind;
  }};
  const valid = () => id && guard?.id === id && !guard.dirty && box.isConnected &&
    document.querySelector(".st-key-final_message textarea")?.value === text &&
    document.querySelector(".st-key-message_fragments textarea")?.value === fragments;
  if (!valid() || guard.tap !== id) return show({_js(NOT_CONFIRMED)});
  guard.tap = null;
  if (!synth || !window.SpeechSynthesisUtterance) return show({_js(UNAVAILABLE)});
  guard.stop?.();
  let sent = false, started = false, done = false;
  let settle;
  const finished = new Promise(resolve => {{ settle = resolve; }});
  const current = () => !done && guard.stop === stop && valid();
  let chosen;
  function checkVoice() {{
    if (!sent || started || done) return;
    const available = synth.getVoices().some(v =>
      v.name === chosen.name && v.lang === chosen.lang && v.voiceURI === chosen.voiceURI &&
      (allowNetwork || v.localService === true));
    if (!available) stop({_js(NO_LOCAL)});
  }}
  function stop(message) {{
    if (done) return;
    done = true;
    observer.disconnect();
    synth.removeEventListener?.("voiceschanged", checkVoice);
    if (guard.stop === stop) guard.stop = null;
    if (message && box.isConnected) show(message);
    if (sent) {{
      guard.draining = Promise.race([finished, new Promise(resolve => setTimeout(resolve, 600))]);
      synth.cancel();
    }}
  }}
  const observer = new MutationObserver(() => {{
    if (!current()) stop({_js(NOT_CONFIRMED)});
  }});
  observer.observe(document.body, {{childList: true, subtree: true}});
  guard.stop = stop;
  try {{
    // If the primer is late, the browser queues the message behind it. An edit
    // still cancels the message, and the 4 s check below reports real failures.
    if (guard.primer) await guard.primer;
    if (guard.draining) await guard.draining;
    if (!current()) return stop({_js(NOT_CONFIRMED)});
    if (!synth.getVoices().length) await new Promise(resolve => {{
      const finish = () => {{
        synth.removeEventListener?.("voiceschanged", finish);
        resolve();
      }};
      synth.addEventListener?.("voiceschanged", finish, {{once: true}});
      setTimeout(finish, 1000);
    }});
    if (!current()) return stop({_js(NOT_CONFIRMED)});
    chosen = pickVoice(synth.getVoices(), navigator.language, allowNetwork);
    if (!chosen) return stop({_js(NO_LOCAL)});
    const utterance = new window.SpeechSynthesisUtterance(text);
    utterance.voice = chosen;
    utterance.lang = chosen.lang;
    utterance.rate = 0.95;
    if (!utterance.voice || (!allowNetwork && utterance.voice.localService !== true))
      return stop({_js(NO_LOCAL)});
    utterance.onstart = () => {{
      if (!current()) return stop({_js(NOT_CONFIRMED)});
      started = true;
      show("Speaking your message…", "busy");
    }};
    const finish = (error) => {{
      settle();
      if (done) return;
      sent = false;
      if (current()) {{
        if (error) show(error === "not-allowed" ? {_js(BLOCKED)} : {_js(FAILED)});
        else show("Spoken aloud. Voice: " + chosen.name + ".", "done");
      }}
      stop();
    }};
    utterance.onend = () => finish();
    utterance.onerror = event => finish(event.error || "failed");
    if (!current()) return stop({_js(NOT_CONFIRMED)});
    synth.addEventListener?.("voiceschanged", checkVoice);
    sent = true;
    synth.speak(utterance);
    setTimeout(() => {{ if (!started && !done) stop({_js(FAILED)}); }}, 4000);
  }} catch {{
    stop({_js(FAILED)});
  }}
}})();
</script>
"""
