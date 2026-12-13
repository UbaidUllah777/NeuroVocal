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


def test_generation_is_available_and_suggestions_start_empty():
    app = AppTest.from_file(str(APP)).run()

    assert not app.exception
    assert {button.label: button.disabled for button in app.button} == {
        "Clear": False,
        "Generate suggestions": False,
    }
    assert not app.text and not app.error and not app.warning
    assert "generation" not in app.session_state
    assert any("Academic prototype" in item.value for item in app.caption)
    assert [heading.value for heading in app.subheader] == ["Sentence suggestions"]
    assert any(
        item.value == "Generate suggestions to see sentence options here."
        for item in app.markdown
    )
    assert not app.get("audio")
