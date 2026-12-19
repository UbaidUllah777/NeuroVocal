"""Framework-free message state: selection, editing, confirmation and invalidation.

These rules are independent of Streamlit so a future web backend can reuse them.
"""

import pytest

from src import message_state as ms


OPTIONS = ("Could I have a cup of hot water, please?", "May I have a cup of hot water?")


def ready(options=OPTIONS):
    """A state that has received current suggestions."""
    started = ms.generation_started(ms.initial())
    return ms.suggestions_ready(started, started.revision, options)


# NV-03 / NVFINAL-4 — selection

def test_initial_state_is_empty_and_unapproved():
    state = ms.initial()
    assert state.options == () and state.selected is None and state.text == ""
    assert state.approval is None and not ms.is_approved(state)


def test_select_copies_option_into_editor_and_highlights_it():
    state = ms.select(ready(), 1)
    assert state.selected == 1
    assert state.text == OPTIONS[1]


def test_select_advances_revision():
    before = ready()
    assert ms.select(before, 0).revision > before.revision


@pytest.mark.parametrize("index", [-1, 2, 99, None])
def test_select_out_of_range_changes_nothing(index):
    before = ready()
    assert ms.select(before, index) == before


def test_select_without_current_options_changes_nothing():
    before = ms.initial()
    assert ms.select(before, 0) == before


def test_reselecting_same_option_preserves_user_edit():
    edited = ms.edit(ms.select(ready(), 0), "Could I have a cup of warm water, please?")
    assert ms.select(edited, 0) == edited


def test_selecting_different_option_replaces_editor_text():
    edited = ms.edit(ms.select(ready(), 0), "My own words.")
    changed = ms.select(edited, 1)
    assert changed.selected == 1 and changed.text == OPTIONS[1]


def test_suggestions_for_an_old_request_are_ignored():
    first = ms.generation_started(ms.initial())
    second = ms.generation_started(first)
    assert ms.suggestions_ready(second, first.revision, OPTIONS) == second


# NV-06 / NVFINAL-5 — editing

def test_edit_preserves_users_exact_text():
    text = "  Could I have a cup of WARM water, please?  "
    assert ms.edit(ms.select(ready(), 0), text).text == text


def test_edit_advances_revision():
    selected = ms.select(ready(), 0)
    assert ms.edit(selected, "warm").revision > selected.revision


def test_edit_with_identical_text_changes_nothing():
    selected = ms.select(ready(), 0)
    assert ms.edit(selected, selected.text) == selected


def test_edit_without_a_selection_changes_nothing():
    before = ready()
    assert ms.edit(before, "typed before choosing") == before


# NV-05 / NVFINAL-6 — explicit confirmation and invalidation

def confirmed(text=None):
    state = ms.select(ready(), 0)
    if text is not None:
        state = ms.edit(state, text)
    state, error = ms.confirm(state)
    assert error is None
    return state


def test_confirm_binds_exact_text_and_current_revision():  # AT-12
    text = "Could I have a cup of warm water, please? "
    before = ms.edit(ms.select(ready(), 0), text)
    after, error = ms.confirm(before)
    assert error is None
    assert after.approval == ms.Approval(text, before.revision)
    assert after.text == text and after.revision == before.revision
    assert ms.is_approved(after)


@pytest.mark.parametrize("blank", ["", " ", "\n\t "])
def test_blank_final_text_cannot_be_confirmed(blank):  # AT-17
    before = ms.edit(ms.select(ready(), 0), blank)
    after, error = ms.confirm(before)
    assert after == before and error
    assert not ms.is_approved(after)


def test_confirm_without_a_selection_is_rejected():
    before = ready()
    after, error = ms.confirm(before)
    assert after == before and error


def test_editing_approved_text_revokes_approval():  # AT-14
    state = ms.edit(confirmed(), "Something else.")
    assert state.approval is None and not ms.is_approved(state)


def test_selecting_a_different_option_revokes_approval():  # AT-15
    state = ms.select(confirmed(), 1)
    assert state.text == OPTIONS[1] and not ms.is_approved(state)


def test_reselecting_the_same_option_keeps_approval():
    state = confirmed()
    assert ms.is_approved(ms.select(state, 0))


@pytest.mark.parametrize("transition", [ms.fragments_changed, ms.reset, ms.generation_started])
def test_context_change_clears_everything(transition):  # AT-16, AT-23, AT-24
    before = confirmed()
    after = transition(before)
    assert after.revision > before.revision
    assert (after.options, after.selected, after.text, after.approval) == ((), None, "", None)
    assert not ms.is_approved(after)


def test_regenerating_identical_options_still_requires_fresh_approval():  # AT-24
    before = confirmed()
    started = ms.generation_started(before)
    again = ms.select(ms.suggestions_ready(started, started.revision, OPTIONS), 0)
    assert again.text == before.text and not ms.is_approved(again)


def test_restoring_previously_approved_text_still_requires_confirmation():  # AT-25
    original = confirmed()
    restored = ms.edit(ms.edit(original, "Changed."), original.text)
    assert restored.text == original.approval.text
    assert not ms.is_approved(restored)


def test_is_approved_rejects_stale_or_mismatched_snapshots():  # AT-27 (state side)
    state = confirmed()
    assert not ms.is_approved(ms.replace(state, approval=ms.Approval(state.text, state.revision - 1)))
    assert not ms.is_approved(ms.replace(state, approval=ms.Approval(state.text + "!", state.revision)))
    blank = ms.replace(state, text="  ", approval=ms.Approval("  ", state.revision))
    assert not ms.is_approved(blank)
