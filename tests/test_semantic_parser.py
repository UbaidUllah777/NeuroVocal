"""Visible development probes. No reserved evaluation data."""
from pathlib import Path

import pytest

from src import suggestion_engine as engine
from src.dataset_loader import load_dataset

DATA = load_dataset(Path(__file__).resolve().parents[1] / "dataset.csv")
# Expected literal details shared by both surface forms.
PROBES = {
    "kindly shut the door": "close the door",
    "would you switch the fan on please?": "on the fan",
    "raise the volume please": "up the volume",
    "please prepare tea for me": "tea for me",
    "could I get 3 cups of cold coffee?": "3 cups of cold coffee",
    "may I have two more glasses of water?": "two more glasses of water",
    "could you please help me with shopping?": "shopping",
    "I need assistance getting up": "getting up",
    "I need assistance": "I need",
    "I feel very cold": "very cold",
    "I'm not warm": "warm",
    "it is very hot here": "very hot",
    "would you phone my father?": "my father",
    "kindly telephone my sister": "my sister",
    "how's your mother doing?": "your mother",
    "how are your children doing?": "your children",
    "where's my sister?": "my sister",
    "where is your bathroom located?": "your bathroom",
    "when is the test?": "the test",
    "let us meet at the park at 9:15": "9:15",
    "shall we meet in half an hour?": "half an hour",
    "let's meet today": "today",
    "many thanks for everything": "everything",
    "thanks for your kindness": "your kindness",
    "I feel sad": "sad",
    "why do you feel happy?": "happy",
    "I want help shopping": "shopping",
    "I would like to eat lunch now": "eat lunch now",
    "no, thank you": "thank",
    "would you like some ice cream?": "ice cream",
}
AMBIGUOUS = [
    "please phone her", "call my", "switch the fan on off", "turn the fan",
    "close it", "let's meet at", "I feel hot and cold", "bring me that",
    "please open or close the door", "how is your", "where is it",
]
REJECT = [
    "turn down the window", "I am not too cold anymore", "may I have 0 cups of water",
    "shall we meet at 30:88", "let's meet around 4", "I can meet at the park",
    "please phone my father unless he is busy", "I need help shopping and shaving",
    "I may be cold", "get me a blanket for her", "I want help yesterday",
    "turn the fan on tomorrow", "I always feel warm", "where is my sister from",
    "may I have a cold glass of water", "how are your mother", "I am happy for you today",
]


@pytest.mark.parametrize("text,detail", PROBES.items())
def test_development(text, detail):
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "success" and len(result.suggestions) == 2
    assert all(detail.lower() in s.lower() for s in result.suggestions)
    assert engine.generate_suggestions(text, DATA[::-1]).suggestions == result.suggestions


@pytest.mark.parametrize("text", AMBIGUOUS)
def test_missing_or_conflicting(text):
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "ambiguous" and result.message and not result.suggestions


@pytest.mark.parametrize("text", REJECT)
def test_unlicensed(text):
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "unsupported" and result.message and not result.suggestions


@pytest.mark.parametrize("text,pair", [
    ("would you please assist me with getting up?",
     ["Could you help me get up?", "Please help me get up."]),
    ("I need assistance getting up", ["I need help getting up.", "I need assistance getting up."]),
    ("please get a blanket for me", ["Could you get me a blanket?", "Please get me a blanket."]),
    ("I'd like to meet with you", ["I would like to meet with you.", "What I would like is to meet with you."]),
    ("may I have hot coffee?", ["Could I have hot coffee, please?", "May I have hot coffee?"]),
])
def test_follow_up_grammar(text, pair):
    assert engine.generate_suggestions(text, DATA).suggestions == pair
    assert engine.generate_suggestions(pair[0], DATA).suggestions == pair


@pytest.mark.parametrize("lead,kind", [("when", "when"), ("what time", "clock")])
@pytest.mark.parametrize("question,ref,details", [
    ("is the test", "2329", {"obj": "test"}),
    ("is my doctor appointment", "2504", {"obj": "doctor's appointment", "owner": "my"}),
    ("is tomorrow's party", "5010", {"obj": "party", "time": "tomorrow"}),
    ("does the bus leave", "2932", {"actor": "bus", "action": "depart"}),
    ("will you return", "2824", {"actor": "listener", "action": "return", "tense": "future"}),
])
def test_temporal_scope(lead, kind, question, ref, details):
    text = f"{lead} {question}?"
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "success" and len(result.suggestions) == 2
    evidence = engine._collect_evidence(DATA)
    frame = engine._interpret(text, evidence).frame
    assert frame.question == kind and frame.time == details.get("time", "")
    assert all(getattr(frame, k) == v for k, v in details.items())
    for option in result.suggestions:
        assert option.startswith(("When ",) if kind == "when" else ("What time ", "At what time "))
        assert engine._read_output(option) == frame == engine._interpret(option, evidence).frame
    reduced = [r for r in DATA if not r.entry_id.endswith(ref)]
    assert engine.generate_suggestions(text, reduced).status == "unsupported"


@pytest.mark.parametrize("measure", [
    "1 cup of water", "1 more glass of water", "one cup of water",
    "2 cups of water", "1 more cup of warm coffee", "1 glass of cold water",
])
def test_measured_quantity(measure):
    result = engine.generate_suggestions(f"Could I have {measure}?", DATA)
    assert result.status == "success"
    assert result.suggestions == [f"Could I have {measure}, please?", f"May I have {measure}?"]
    for option in result.suggestions:
        frame = engine._read_output(option)
        assert frame.quantity == measure.split()[0]
        assert frame.additional == (" more " in measure)
        assert engine.generate_suggestions(option, DATA).suggestions == result.suggestions


@pytest.mark.parametrize("measure", [
    "1 cups", "1 more glasses", "2 cup", "0 cups", "01 cups", "1.0 cups",
    "1/2 cup", "-1 cups", "100 cups", "1 more more glass", "one glasses",
])
def test_invalid_measure(measure):
    text = f"May I have {measure} of water?"
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "unsupported" and not result.suggestions
    assert engine._read_output(text) is None


@pytest.mark.parametrize("text", ["will you call my father?", "will you open the window", "will you help me?"])
def test_unclear_intent(text):
    result = engine.generate_suggestions(text, DATA)
    assert result.status == "ambiguous" and not result.suggestions
    assert "request" in result.message and "future" in result.message


@pytest.mark.parametrize("text,predicate", [
    ("will you turn up the volume?", "turn up the volume"),
    ("will you please call my father?", "call my father"),
    ("will you call my father, please?", "call my father"),
    ("will you kindly help me?", "help me"),
    ("would you call my father?", "call my father"),
    ("could you call my father?", "call my father"),
])
def test_conventional_request(text, predicate):
    assert engine.generate_suggestions(text, DATA).suggestions == [
        f"Could you {predicate}?", f"Please {predicate}."
    ]
