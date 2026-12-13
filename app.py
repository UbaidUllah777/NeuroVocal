"""NeuroVocal's initial guest communication screen."""

import streamlit as st

from src.input_processing import validate_fragments


def clear_validation() -> None:
    st.session_state.pop("fragment_validation", None)


def clear_message() -> None:
    st.session_state["message_fragments"] = ""
    clear_validation()


def check_message() -> None:
    raw_text = st.session_state["message_fragments"]
    st.session_state["fragment_validation"] = (raw_text, validate_fragments(raw_text))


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

        .st-key-check_message button {
            background-color: #0f766e;
            border-color: #0f766e;
            color: #fff;
        }

        .st-key-check_message button:hover {
            background-color: #115e59;
            border-color: #115e59;
        }

        .st-key-neurovocal_input:has(textarea:focus) .st-key-fragment_feedback {
            display: none;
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
    )

    with st.container(horizontal=True, gap="xsmall"):
        st.button("Check message", key="check_message", type="primary", on_click=check_message)
        st.button("Clear", key="clear_fragments", on_click=clear_message)
        st.button("Generate suggestions", key="generate_suggestions", disabled=True)

    validation = st.session_state.get("fragment_validation")
    if validation is not None and validation[0] != raw_text:
        clear_validation()
        validation = None
    if validation is not None:
        _, result = validation
        with st.container(key="fragment_feedback"):
            if result.is_valid:
                st.success("Message is ready for future sentence suggestions.")
            else:
                st.error(result.error)

    st.caption("Sentence generation will be available after Phase 2 integration.")

with st.container(key="neurovocal_suggestions", border=True, gap="xsmall"):
    st.subheader("Sentence suggestions", anchor=False)
    st.markdown("Sentence options will appear here when generation is available.")

st.markdown("**You control what is spoken.** You’ll approve the exact message before choosing to speak it.")
st.caption("Academic prototype. Use fictional examples.")
