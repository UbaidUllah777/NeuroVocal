"""NeuroVocal: type fragments, choose a sentence, edit, confirm, then speak it."""

from html import escape
from math import isfinite
from pathlib import Path
import re
from uuid import uuid4

import streamlit as st

from src import message_state as ms
from src.dataset_loader import load_dataset
from src.input_processing import validate_fragments
from src.suggestion_engine import SuggestionResult, generate_suggestions
from src.text_to_speech import client_speech_html, request_speech, speech_unlock_html


REFERENCE = Path(__file__).resolve().with_name("dataset.csv")
RECOVERY = "Suggestions are unavailable. Please try again or reload the app."
EDITOR = "final_message"
SPEAK = "speak_message"


# Message state. Every transition goes through src.message_state.

def message() -> ms.MessageState:
    return st.session_state.setdefault("message", ms.initial())


def set_message(state: ms.MessageState) -> None:
    st.session_state["message"] = state


def discard_result(transition=ms.fragments_changed) -> None:
    """Drop suggestions, selection, editor text and approval for a new context."""
    st.session_state.pop("generation", None)
    st.session_state.pop(EDITOR, None)
    set_message(transition(message()))


def clear_message() -> None:
    st.session_state["message_fragments"] = ""
    discard_result(ms.reset)


def sync_pending_edits() -> None:
    """Apply edits the browser sent with this action before acting on old state.

    Widget callbacks have no guaranteed order, so a tap on Select, Confirm or
    Speak can arrive together with a fragment or editor change.
    """
    current = st.session_state.get("generation")
    if current is not None and current[0] != st.session_state.get("message_fragments", ""):
        discard_result()
    state = message()
    if state.selected is not None and EDITOR in st.session_state:
        set_message(ms.edit(state, st.session_state[EDITOR]))


def on_select(index: int) -> None:
    sync_pending_edits()
    state = message()
    chosen = ms.select(state, index)
    if chosen is not state:
        set_message(chosen)
        st.session_state[EDITOR] = chosen.text


def on_confirm() -> None:
    sync_pending_edits()
    state, error = ms.confirm(message())  # Silent: never plays audio.
    set_message(state)
    if not error:
        # Reconfirming restored text must mint a fresh browser approval.
        st.session_state["approval_id"] = f"{state.revision}-{uuid4().hex}"
    if error:
        st.session_state["notice"] = ("warning", error)


def queue_playback(text: str) -> None:
    nonce = st.session_state.get("speech_nonce", 0) + 1
    st.session_state["speech_nonce"] = nonce
    st.session_state["playback"] = (nonce, text, st.session_state.get("approval_id"))


def on_speak() -> None:
    sync_pending_edits()
    outcome = request_speech(message(), queue_playback)
    if outcome.message:
        kind = "warning" if outcome.status == "rejected" else "error"
        st.session_state["notice"] = (kind, outcome.message)


# Suggestions (Phase 2 contract, unchanged).

def valid_result(result: SuggestionResult) -> bool:
    """Reject malformed batches as a whole. Meaning checks belong to the engine."""
    if (not isinstance(result, SuggestionResult) or not isinstance(result.suggestions, list)
            or type(result.elapsed_ms) is not float or not isfinite(result.elapsed_ms)
            or result.elapsed_ms < 0):
        return False
    options = result.suggestions
    if result.status != "success":
        # The engine uses short plain-language guidance. Keep paths, markup
        # and multiline diagnostics out of Markdown-capable alert widgets.
        return (result.status in ("unsupported", "ambiguous", "error") and not options
                and isinstance(result.message, str)
                and re.fullmatch(r"[A-Z][A-Za-z ',.?!’\-]{1,199}", result.message) is not None)
    if result.message is not None or len(options) not in (2, 3):
        return False
    keys = set()
    for sentence in options:
        if not isinstance(sentence, str) or not re.fullmatch((
                r"[A-Z](?:[A-Za-z ',’\-]|(?<= )(?:[1-9][0-9]?|(?:1[0-2]|[1-9]):[0-5][0-9])"
                r"(?= |[.?!]))+[.?!]"), sentence):
            return False
        words = re.findall(r"[a-z]+", sentence.lower())
        if len(words) < 2:
            return False
        keys.add(tuple(words))
    return len(keys) == len(options)


def process_message(raw: str) -> tuple[str, ...]:
    """Return the current options or one safe status message for this guest."""
    try:
        validation = validate_fragments(raw)
        if not validation.is_valid:
            return ("validation", validation.error)
        with st.spinner("Generating suggestions…"):
            # Small static file. Load once per explicit request, never on a rerun.
            result = generate_suggestions(validation.normalized_text, load_dataset(REFERENCE))
            if valid_result(result):
                if result.status == "success":
                    return ("success", *result.suggestions)
                if result.status != "error":
                    return (result.status, result.message)
    except Exception:
        # Keep resource details and private text out of the guest interface.
        pass
    return ("error", RECOVERY)


def show_notice() -> None:
    notice = st.session_state.pop("notice", None)
    if notice:
        (st.warning if notice[0] == "warning" else st.error)(notice[1])


# Page

st.set_page_config(page_title="NeuroVocal", page_icon=":material/record_voice_over:",
                   layout="centered")
st.set_option("client.toolbarMode", "minimal")

st.html(
    """
    <style>
        :root {
            --nv-ink: #12322f;
            --nv-spruce: #0f766e;
            --nv-spruce-deep: #0b5a54;
            --nv-lichen: #e3f1ee;
            --nv-line: #cfe0dc;
            --nv-ochre: #9a5b0a;
            --nv-ochre-wash: #fdf3e2;
        }

        [data-testid="stAppDeployButton"] { display: none; }

        /* Read by screen readers, hidden from view. */
        .nv-sr-only {
            position: absolute;
            inline-size: 1px;
            block-size: 1px;
            overflow: hidden;
            clip-path: inset(50%);
            white-space: nowrap;
        }

        [data-testid="stMainBlockContainer"] {
            max-width: 42rem;
            padding-block: 3rem 2.5rem;
        }

        /* Wordmark */
        .st-key-neurovocal_heading h1 {
            font-size: 2.5rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: var(--nv-ink);
            padding-block: 0;
        }

        .st-key-neurovocal_heading p {
            font-size: 1.125rem;
            color: var(--nv-spruce-deep);
            font-weight: 600;
        }

        /* The four stages form one sequence: a numbered rail joins them. */
        .st-key-neurovocal_input,
        .st-key-neurovocal_suggestions,
        .st-key-neurovocal_compose,
        .st-key-neurovocal_speak {
            position: relative;
            padding-inline-start: 3.25rem;
            padding-block-end: 1.75rem;
        }

        .st-key-neurovocal_input::before,
        .st-key-neurovocal_suggestions::before,
        .st-key-neurovocal_compose::before,
        .st-key-neurovocal_speak::before {
            position: absolute;
            inset-block-start: 0.1rem;
            inset-inline-start: 0;
            display: grid;
            place-items: center;
            inline-size: 2.25rem;
            block-size: 2.25rem;
            border-radius: 50%;
            background: var(--nv-spruce);
            color: #fff;
            font-weight: 700;
            font-size: 1.05rem;
        }

        .st-key-neurovocal_input::before { content: "1"; }
        .st-key-neurovocal_suggestions::before { content: "2"; }
        .st-key-neurovocal_compose::before { content: "3"; }
        .st-key-neurovocal_speak::before { content: "4"; }

        .st-key-neurovocal_input::after,
        .st-key-neurovocal_suggestions::after,
        .st-key-neurovocal_compose::after {
            content: "";
            position: absolute;
            inset-block: 2.75rem 0.25rem;
            inset-inline-start: calc(1.125rem - 1px);
            border-inline-start: 2px solid var(--nv-line);
        }

        .st-key-neurovocal_input h2,
        .st-key-neurovocal_suggestions h3,
        .st-key-neurovocal_compose h3,
        .st-key-neurovocal_speak h3 {
            font-size: 1.375rem;
            font-weight: 700;
            padding-block: 0.35rem 0;
        }

        /* Step 1: fragments */
        .st-key-neurovocal_input textarea,
        .st-key-neurovocal_compose textarea {
            font-size: 1.1875rem;
            line-height: 1.5;
        }

        .st-key-neurovocal_input label p,
        .st-key-neurovocal_compose label p {
            font-size: 1rem;
            font-weight: 600;
        }

        .st-key-neurovocal_input button,
        .st-key-confirm_message button {
            min-height: 3rem;
            padding-inline: 1.25rem;
            font-weight: 600;
        }

        /* Step 2: each option is one large tap target (at least 48 CSS px). */
        [class*="st-key-option_"] button {
            min-height: 3.5rem;
            justify-content: flex-start;
            text-align: start;
            padding: 0.85rem 1rem;
            border: 2px solid var(--nv-line);
            background: #fff;
            color: var(--nv-ink);
        }

        [class*="st-key-option_"] button > div {
            justify-content: flex-start;
            inline-size: 100%;
        }

        [class*="st-key-option_"] button p {
            font-size: 1.1875rem;
            line-height: 1.4;
        }

        [class*="st-key-option_"] button:hover {
            border-color: var(--nv-spruce);
            background: #fff;
            color: var(--nv-ink);
        }

        [class*="st-key-option_"] [data-testid="stBaseButton-primary"],
        [class*="st-key-option_"] [data-testid="stBaseButton-primary"]:hover {
            background: var(--nv-lichen);
            border-color: var(--nv-spruce);
            box-shadow: inset 0.35rem 0 0 var(--nv-spruce);
            color: var(--nv-ink);
            font-weight: 600;
        }

        /* Step 3: approval status */
        .st-key-status_confirmed p,
        .st-key-status_pending p {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            margin: 0;
            padding: 0.35rem 0.8rem;
            border-radius: 999px;
            font-weight: 600;
            font-size: 0.95rem;
        }

        .st-key-status_confirmed p { background: var(--nv-lichen); color: var(--nv-spruce-deep); }
        .st-key-status_pending p { background: var(--nv-ochre-wash); color: var(--nv-ochre); }

        /* Step 4: the approved message, said by the user. */
        .st-key-approved_bubble,
        .st-key-pending_bubble {
            position: relative;
            padding: 1.25rem 1.4rem;
            border-radius: 1.5rem 1.5rem 1.5rem 0.4rem;
        }

        .st-key-approved_bubble {
            background: var(--nv-spruce-deep);
            color: #fff;
            animation: nv-arrive 260ms cubic-bezier(0.2, 0.9, 0.3, 1.2);
        }

        .st-key-approved_bubble [data-testid="stText"],
        .st-key-approved_bubble [data-testid="stText"] span {
            font-family: inherit;
            font-size: 1.625rem;
            line-height: 1.35;
            font-weight: 600;
            color: #fff;
            white-space: pre-wrap;
            overflow-wrap: anywhere;
        }

        .st-key-pending_bubble {
            border: 2px dashed var(--nv-line);
            color: #4d6662;
        }

        .st-key-speak_message button {
            min-height: 4.5rem;
            border-radius: 1rem;
            background: var(--nv-ink);
            border-color: var(--nv-ink);
        }

        .st-key-speak_message button p,
        .st-key-speak_message button span {
            font-size: 1.5rem;
            font-weight: 700;
        }

        .st-key-speak_message button:hover:not(:disabled) {
            background: var(--nv-spruce-deep);
            border-color: var(--nv-spruce-deep);
        }

        .st-key-speak_message button:disabled,
        body[data-nv-stale] .st-key-speak_message button,
        body[data-nv-stale] .st-key-speak_message button:hover {
            background: #e9efed;
            border-color: var(--nv-line);
            color: #5d716e;
        }

        /* The browser saw an edit the server has not: show the approval as withdrawn. */
        body[data-nv-stale] .st-key-speak_message button { cursor: not-allowed; }

        body[data-nv-stale] .st-key-status_confirmed,
        body[data-nv-stale] .st-key-approved_bubble,
        body[data-nv-stale] #nv-speech { display: none; }

        #nv-guard:not(:empty) {
            padding: 1.25rem 1.4rem;
            border: 2px dashed var(--nv-line);
            border-radius: 1.5rem 1.5rem 1.5rem 0.4rem;
            color: var(--nv-ochre);
            font-weight: 600;
        }

        button:focus-visible {
            outline: 3px solid var(--nv-spruce) !important;
            outline-offset: 3px;
        }

        @keyframes nv-arrive {
            from { opacity: 0; transform: translateY(0.4rem) scale(0.98); }
            to { opacity: 1; transform: none; }
        }

        @media (prefers-reduced-motion: reduce) {
            .st-key-approved_bubble { animation: none; }
        }

        @media (max-width: 40rem) {
            [data-testid="stMainBlockContainer"] { padding-block: 1.75rem 2rem; }
            .st-key-neurovocal_heading h1 { font-size: 2.1rem; }
            .st-key-neurovocal_input,
            .st-key-neurovocal_suggestions,
            .st-key-neurovocal_compose,
            .st-key-neurovocal_speak { padding-inline-start: 2.75rem; }
            .st-key-neurovocal_input::before,
            .st-key-neurovocal_suggestions::before,
            .st-key-neurovocal_compose::before,
            .st-key-neurovocal_speak::before { inline-size: 2rem; block-size: 2rem; }
            .st-key-neurovocal_input::after,
            .st-key-neurovocal_suggestions::after,
            .st-key-neurovocal_compose::after { inset-inline-start: calc(1rem - 1px); }
        }
    </style>
    """
)

with st.container(key="neurovocal_heading", gap="xxsmall"):
    st.title("NeuroVocal", anchor=False)
    st.markdown("AI suggests. You decide.")

with st.container(key="neurovocal_input"):
    st.header("Express yourself", anchor=False)
    st.markdown("Type a few words about what you want to say.")
    raw_text = st.text_area(
        "Message fragments",
        key="message_fragments",
        height=150,
        placeholder="water hot cup",
        on_change=discard_result,
    )

    with st.container(horizontal=True, gap="xsmall"):
        generate = st.button("Generate suggestions", key="generate_suggestions", type="primary",
                             icon=":material/auto_awesome:")
        cleared = st.button("Clear", key="clear_fragments", on_click=clear_message)

with st.container(key="neurovocal_suggestions", gap="small"):
    st.subheader("Sentence suggestions", anchor=False)
    # Replace the entire previous result before any potentially slow work.
    display = st.empty()
    if generate and not cleared:
        discard_result(ms.generation_started)
        started = message()
        st.session_state["generation"] = (raw_text, process_message(raw_text))
        status, *items = st.session_state["generation"][1]
        if status == "success":
            set_message(ms.suggestions_ready(message(), started.revision, items))

    current = st.session_state.get("generation")
    if current is not None and current[0] != raw_text:
        discard_result()
        current = None
    state = message()
    with display.container():
        if current is None:
            st.markdown("Generate suggestions to see sentence options here.")
        else:
            status, *items = current[1]
            if status == "success":
                st.markdown("Tap the sentence closest to what you mean.")
                for index, option in enumerate(state.options):
                    chosen = index == state.selected
                    st.button(option, key=f"option_{index}", on_click=on_select, args=(index,),
                              type="primary" if chosen else "secondary", width="stretch",
                              icon=":material/check_circle:" if chosen else None)
                if state.selected is not None:
                    st.markdown(
                        '<span class="nv-sr-only" role="status" aria-live="polite">'
                        f"Selected: {escape(state.options[state.selected])} "
                        "It is now in the Final message box.</span>",
                        unsafe_allow_html=True,
                    )
            elif status in ("ambiguous", "unsupported"):
                st.warning(items[0])
            else:
                st.error(items[0])

if state.selected is not None:
    approved = ms.is_approved(state)

    with st.container(key="neurovocal_compose", gap="small"):
        st.subheader("Check your message", anchor=False)
        st.text_area("Final message", key=EDITOR, height=110, on_change=sync_pending_edits,
                     help="Change any words. Nothing is spoken until you confirm and press Speak.")
        with st.container(horizontal=True, gap="small", vertical_alignment="center"):
            st.button("Confirm message", key="confirm_message", on_click=on_confirm,
                      type="primary" if not approved else "secondary",
                      icon=":material/task_alt:")
            if approved:
                with st.container(key="status_confirmed", width="content"):
                    st.markdown(":material/check_circle: Confirmed")
            else:
                with st.container(key="status_pending", width="content"):
                    st.markdown(":material/pending: Not confirmed yet")
        if st.session_state.get("notice", ("",))[0] == "warning" and not approved:
            show_notice()

    with st.container(key="neurovocal_speak", gap="small"):
        st.subheader("Speak", anchor=False)
        if approved:
            with st.container(key="approved_bubble"):
                st.text(state.approval.text)
        else:
            with st.container(key="pending_bubble"):
                st.markdown("Confirm your message to turn on Speak.")
        approval_id = st.session_state.get("approval_id") if approved else None
        st.html(speech_unlock_html(SPEAK, approval_id), unsafe_allow_javascript=True)
        st.button("Speak", key=SPEAK, on_click=on_speak, disabled=not approved, type="primary",
                  icon=":material/volume_up:", width="stretch")
        show_notice()
        playback = st.session_state.pop("playback", None)
        if playback and approval_id and playback[2] == approval_id and playback[1] == state.text:
            st.html(client_speech_html(state.text, playback[0], approval_id=approval_id,
                                       fragments=raw_text), unsafe_allow_javascript=True)
else:
    st.session_state.pop("notice", None)
    st.session_state.pop("playback", None)

st.markdown("**You control what is spoken.** You’ll approve the exact message before choosing to speak it.")
st.caption("Academic prototype. Use fictional examples.")
