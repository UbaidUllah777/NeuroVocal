"""Substitute a second sentence after interpretation, before verification."""
from pathlib import Path

import pytest

from src import suggestion_engine as engine
from src.dataset_loader import load_dataset

DATA = load_dataset(Path(__file__).resolve().parents[1] / "dataset.csv")


@pytest.mark.parametrize("text,bad", [
    ("please phone my father", "I will call my father."),
    ("phone my father", "Please call my husband."),
    ("how's your mother", "How is my mother doing?"),
    ("how's your mother", "How is your father doing?"),
    ("where's my sister", "Where is your sister located?"),
    ("I'm not warm", "I feel warm."),
    ("I am too tired", "I feel very tired."),
    ("I want help shopping", "I need assistance with shopping."),
    ("I would like to meet with you", "What I want is to meet with you."),
    ("may I have two more glasses of water", "May I have two glasses of water?"),
    ("may I have 3 cups of water", "May I have 4 cups of water?"),
    ("may I have 3 cups of water", "May I have 3 glasses of water?"),
    ("may I have 3 cups of hot water", "May I have 3 cups of cold water?"),
    ("may I have 3 cups of hot water", "May I have 3 cups of hot coffee?"),
    ("may I have another cup of water", "May I have a cup of water?"),
    ("shall we meet at 8:10 pm", "Shall we meet up at 8:10 am?"),
    ("shall we meet at 8:10 pm", "Can we meet up at 8:10 pm?"),
    ("shall we meet at 8:10 pm", "Could we meet up at 8:10 pm?"),
    ("shall we meet in half an hour", "Shall we meet up today?"),
    ("let's meet at the park today", "Let's meet up today."),
    ("let's meet today", "Can we meet up today?"),
    ("switch on heat", "Please turn up the heat."),
    ("would you like ice cream?", "May I have some ice cream?"),
    ("how are you", "How are you\ndoing?"),
    ("how are you", "How are you\rdoing?"),
    ("how are you", "How are you\x00doing?"),
])
def test_corruption(monkeypatch, text, bad):
    normal = engine.generate_suggestions(text, DATA)
    assert normal.status == "success"
    monkeypatch.setattr(engine, "_compose", lambda _: [normal.suggestions[0], bad])
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "unsupported" and not result.suggestions


@pytest.mark.parametrize("broad,clock", [
    ("When is the test?", "What time is the test?"),
    ("When is my doctor's appointment?", "At what time is my doctor's appointment?"),
    ("When will you return?", "What time will you be back?"),
    ("When does the bus depart?", "What time does the bus leave?"),
    ("When is tomorrow's party?", "At what time is the party tomorrow?"),
])
@pytest.mark.parametrize("narrow", [True, False])
def test_temporal_corruption(monkeypatch, broad, clock, narrow):
    source, corrupt = (broad, clock) if narrow else (clock, broad)
    assert engine._read_output(corrupt) is not None
    test_corruption(monkeypatch, source, corrupt)


@pytest.mark.parametrize("source,corrupt", [
    ("When is the test?", "When is my doctor's appointment?"),
    ("When is my doctor's appointment?", "When is your doctor's appointment?"),
    ("When will you return?", "When did you return?"),
    ("When does the bus leave?", "When does the bus arrive?"),
    ("When is tomorrow's party?", "When is the party?"),
    ("When is the test?", "When is the test tomorrow?"),
    ("When is the test?", "When is the test at 9:15?"),
    ("May I have 1 cup of water?", "May I have 2 cups of water?"),
    ("May I have 1 more glass of water?", "May I have 1 glass of water?"),
    ("May I have 1 cup of water?", "May I have 1 glass of water?"),
    ("May I have 1 cup of hot water?", "May I have 1 cup of cold water?"),
    ("May I have 1 cup of coffee?", "May I have 1 cup of water?"),
])
def test_detail_corruption(monkeypatch, source, corrupt):
    test_corruption(monkeypatch, source, corrupt)
