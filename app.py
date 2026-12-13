"""NeuroVocal guest input and read-only sentence suggestions."""

from math import isfinite
from pathlib import Path
import re

import streamlit as st

from src.dataset_loader import load_dataset
from src.input_processing import validate_fragments
from src.suggestion_engine import SuggestionResult, generate_suggestions


REFERENCE = Path(__file__).resolve().with_name("dataset.csv")
RECOVERY = "Suggestions are unavailable. Please try again or reload the app."


def discard_result() -> None:
    st.session_state.pop("generation", None)


def clear_message() -> None:
    st.session_state["message_fragments"] = ""
    discard_result()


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
        if not isinstance(sentence, str) or not re.fullmatch(r"[A-Z][A-Za-z ',’\-]+[.?!]", sentence):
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


st.set_page_config(page_title="NeuroVocal", layout="centered")
st.set_option("client.toolbarMode", "minimal")

st.html(
    """
    <style>
        [data-testid="stAppDeployButton"] {
            display: none;
        }

        [data-testid="stMainBlockContainer"] {
            padding-block: 3.5rem 2rem;
        }

        .st-key-neurovocal_heading {
            border-inline-start: 4px solid #0f766e;
            padding-inline-start: 1rem;
        }

        .st-key-neurovocal_heading h1 {
            color: #087b70;
            color: color-mix(in srgb, #087b70 70%, currentColor);
        }

        .st-key-neurovocal_input textarea {
            font-size: 1.0625rem;
            line-height: 1.5;
        }

        .st-key-neurovocal_input label p {
            font-size: 1rem;
            font-weight: 600;
        }

        .st-key-generate_suggestions button {
            background-color: #0f766e;
            border-color: #0f766e;
            color: #fff;
        }

        .st-key-generate_suggestions button:hover {
            background-color: #115e59;
            border-color: #115e59;
        }

        .st-key-neurovocal_input button {
            min-height: 44px;
        }

        .st-key-neurovocal_suggestions [data-testid="stText"] {
            font: inherit;
            font-size: 1.125rem;
            line-height: 1.5;
            overflow-wrap: anywhere;
        }

        .st-key-neurovocal_suggestions {
            background-color: rgba(13, 148, 136, 0.07);
            border-radius: 0.75rem;
        }
    </style>
    """
)

with st.container(key="neurovocal_heading", gap="xxsmall"):
    st.title("NeuroVocal", anchor=False)
    st.markdown("AI suggests. You decide.")

with st.container(key="neurovocal_input", border=True):
    st.header("Express yourself", anchor=False)
    st.markdown("Type a few words about what you want to say.")
    raw_text = st.text_area(
        "Message fragments",
        key="message_fragments",
        height=204,
        placeholder="water hot cup",
        on_change=discard_result,
    )

    with st.container(horizontal=True, gap="xsmall"):
        generate = st.button("Generate suggestions", key="generate_suggestions", type="primary")
        cleared = st.button("Clear", key="clear_fragments", on_click=clear_message)

with st.container(key="neurovocal_suggestions", border=True, gap="xsmall"):
    st.subheader("Sentence suggestions", anchor=False)
    # Replace the entire previous result before any potentially slow work.
    display = st.empty()
    if cleared or generate:
        discard_result()
    if generate and not cleared:
        st.session_state["generation"] = (raw_text, process_message(raw_text))

    current = st.session_state.get("generation")
    if current is not None and current[0] != raw_text:
        discard_result()
        current = None
    with display.container():
        if current is None:
            st.markdown("Generate suggestions to see sentence options here.")
        else:
            status, *items = current[1]
            if status == "success":
                for option in items:
                    with st.container(border=True):
                        st.text(option)
            elif status in ("ambiguous", "unsupported"):
                st.warning(items[0])
            else:
                st.error(items[0])

st.markdown("**You control what is spoken.** You’ll approve the exact message before choosing to speak it.")
st.caption("Academic prototype. Use fictional examples.")
