"""Message state for selection, editing, confirmation and speech approval.

Pure functions over an immutable state. No Streamlit imports, so the same rules
can back a future web API. Every transition returns a new state.
"""

from dataclasses import dataclass, replace


@dataclass(frozen=True)
class Approval:
    """The exact text a user confirmed, bound to the revision it was confirmed at."""

    text: str
    revision: int


@dataclass(frozen=True)
class MessageState:
    revision: int = 0
    options: tuple[str, ...] = ()
    selected: int | None = None
    text: str = ""
    approval: Approval | None = None


def initial() -> MessageState:
    return MessageState()


def _new_context(state: MessageState) -> MessageState:
    """Advance the revision and drop options, selection, editor text and approval."""
    return MessageState(revision=state.revision + 1)


def fragments_changed(state: MessageState) -> MessageState:
    return _new_context(state)


def generation_started(state: MessageState) -> MessageState:
    """Invalidate before generating, even if the same options come back or it fails."""
    return _new_context(state)


def reset(state: MessageState) -> MessageState:
    return _new_context(state)


def suggestions_ready(state: MessageState, revision: int, options) -> MessageState:
    """Apply options only if they belong to the request that is still current."""
    if revision != state.revision:
        return state
    return replace(state, options=tuple(options))


def select(state: MessageState, index: int | None) -> MessageState:
    """One action selects, highlights and fills the editor. Reselecting is a no-op."""
    if (not isinstance(index, int) or not 0 <= index < len(state.options)
            or index == state.selected):
        return state
    return replace(state, revision=state.revision + 1, selected=index,
                   text=state.options[index], approval=None)


def edit(state: MessageState, text: str) -> MessageState:
    """Keep the user's exact wording. Any real change revokes approval."""
    if state.selected is None or text == state.text:
        return state
    return replace(state, revision=state.revision + 1, text=text, approval=None)


CONFIRM_BLANK = "Choose a sentence and make sure it has words before confirming."


def confirm(state: MessageState) -> tuple[MessageState, str | None]:
    """Silently bind the exact current text to the current revision."""
    if state.selected is None or not state.text.strip():
        return state, CONFIRM_BLANK
    return replace(state, approval=Approval(state.text, state.revision)), None


def is_approved(state: MessageState) -> bool:
    """Approval holds only for the exact, nonblank text at the same revision."""
    approval = state.approval
    return (approval is not None and bool(state.text.strip())
            and approval.revision == state.revision and approval.text == state.text)
