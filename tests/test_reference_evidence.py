"""Reference contracts and composition, independent of fixture IDs at runtime."""
from dataclasses import replace
from pathlib import Path

import pytest

from src import suggestion_engine as engine
from src.dataset_loader import load_dataset

DATA = load_dataset(Path(__file__).resolve().parents[1] / "dataset.csv")


@pytest.mark.parametrize("text,required", [
    ("kindly phone my husband", "4417"),
    ("how's your mother doing", "0369"),
    ("how are your kids", "2272"),
    ("where is my sister located", "1449"),
    ("I feel very cold", "4703"),
    ("I feel very cold", "0815"),
    ("could I get two cups of water", "3276"),
    ("shall we meet in half an hour", "1898"),
    ("let's meet at the park at 11", "2674"),
    ("would you kindly help me with shopping", "4178"),
    ("thanks for your kindness", "2019"),
    ("I feel sad", "2805"),
    ("may I have some coffee", "0670"),
    ("switch on the air conditioner", "1754"),
    ("would you like some ice cream", "0887"),
])
def test_content_dependency(text, required):
    row, = [r for r in DATA if r.entry_id.endswith(required)]
    rest = [r for r in DATA if r != row]
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "success"
    assert engine.generate_suggestions(text, rest).status == "unsupported"
    assert engine.generate_suggestions(text, DATA[1:]).suggestions == result.suggestions
    for field in ("fragment", "original_sentence", "intended_meaning"):
        changed = replace(row, **{field: "Not " + getattr(row, field)})
        assert engine.generate_suggestions(text, rest + [changed]).status == "unsupported"
    moved = replace(row, entry_id="NV-REF-0001", source_id="sent_train_aac.txt:1")
    assert engine.generate_suggestions(text, rest + [moved]).suggestions == result.suggestions


def test_order_and_evidence_for_every_reference():
    for row in DATA:
        a, b = (engine.generate_suggestions(row.fragment, rows) for rows in (DATA, DATA[::-1]))
        assert (a.status, a.message, a.suggestions) == (b.status, b.message, b.suggestions)
        if a.status == "success":
            meaning = engine._interpret(row.fragment, engine._collect_evidence(DATA))
            assert meaning.evidence and meaning.consumed == tuple(row.fragment.lower().split())
