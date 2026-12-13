"""Guest-access checks against the real Streamlit entry point."""

from pathlib import Path

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


def test_guest_lands_on_communication_screen():
    app = AppTest.from_file(str(APP)).run()

    assert not app.exception
    assert [title.value for title in app.title] == ["NeuroVocal"]
    assert [header.value for header in app.header] == ["Express yourself"]
    assert any(item.value == "AI suggests. You decide." for item in app.markdown)
    assert len(app.text_area) == 1
    assert not app.text_input


def test_labelled_fragment_input_is_local_to_each_guest_session():
    app = AppTest.from_file(str(APP)).run()
    field = app.text_area(key="message_fragments")

    assert field.label == "Message fragments"
    assert not field.disabled
    assert field.value == ""

    app = field.set_value("water hot cup").run()
    other_guest = AppTest.from_file(str(APP)).run()

    assert not app.exception
    assert not other_guest.exception
    assert app.text_area(key="message_fragments").value == "water hot cup"
    assert other_guest.text_area(key="message_fragments").value == ""


def test_unavailable_actions_and_empty_suggestions_are_clear():
    app = AppTest.from_file(str(APP)).run()

    assert not app.exception
    assert {button.label: button.disabled for button in app.button} == {
        "Check message": False,
        "Clear": False,
        "Generate suggestions": True,
    }
    assert any(item.value == "Sentence generation will be available after Phase 2 integration."
               for item in app.caption)
    assert [heading.value for heading in app.subheader] == ["Sentence suggestions"]
    assert any(
        item.value == "Sentence options will appear here when generation is available."
        for item in app.markdown
    )
    assert not app.get("audio")
