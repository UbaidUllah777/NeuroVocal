"""Development cases only. All reference changes are in memory."""

from copy import deepcopy
from dataclasses import fields, replace
from math import isfinite
from pathlib import Path
import re

import pytest

from src import suggestion_engine as engine
from src.dataset_loader import load_dataset
from src.input_processing import validate_fragments


@pytest.fixture(scope="module")
def data():
    return load_dataset(Path(__file__).resolve().parents[1] / "dataset.csv")


def check(result, status):
    assert [f.name for f in fields(result)] == ["status", "suggestions", "message", "elapsed_ms"]
    assert result.status == status
    assert type(result.elapsed_ms) is float and isfinite(result.elapsed_ms) and result.elapsed_ms >= 0
    assert isinstance(result.suggestions, list)
    if status == "success":
        assert result.message is None
        assert 2 <= len(result.suggestions) <= 3
        keys = set()
        for sentence in result.suggestions:
            assert re.fullmatch(r"[A-Z][^.!?\n]+[.?!]", sentence)
            keys.add(tuple(re.findall(r"\w+", sentence.lower().replace("don't", "do not"))))
        assert len(keys) == len(result.suggestions)
    else:
        assert result.suggestions == []
        assert isinstance(result.message, str) and len(result.message.split()) >= 3


@pytest.mark.parametrize("text, phrase", [
    ("water hot cup", "a cup of hot water"),
    ("cup water hot", "a cup of hot water"),
    ("cold water glass", "a glass of cold water"),
    ("glass cold water", "a glass of cold water"),
    ("coffee warm cup", "a cup of warm coffee"),
    ("cup coffee cold", "a cup of cold coffee"),
    ("Can I have a cup of hot coffee?", "a cup of hot coffee"),
    ("May I have some water please?", "some water"),
])
def test_receipt(data, text, phrase):
    result = engine.generate_suggestions(text, data)
    check(result, "success")
    assert result.suggestions == [f"Could I have {phrase}, please?", f"May I have {phrase}?"]


@pytest.mark.parametrize("text, action", [
    ("close window please", "close the window"),
    ("please open the window", "open the window"),
    ("please shut door", "close the door"),
    ("please call my sister", "call my sister"),
    ("Could you call my father?", "call my father"),
    ("call my husband", "call my husband"),
    ("please get me a blanket", "get me a blanket"),
    ("please bring me another blanket", "bring me another blanket"),
])
def test_actions(data, text, action):
    result = engine.generate_suggestions(text, data)
    check(result, "success")
    assert result.suggestions == [f"Could you {action}?", f"Please {action}."]


@pytest.mark.parametrize("text, expected", [
    ("very tired", ["I am very tired.", "I feel very tired."]),
    ("I feel cold", ["I am cold.", "I feel cold."]),
    ("I feel too hot", ["I am too hot.", "I feel too hot."]),
    ("I\u2019m not tired yet", ["I am not tired yet.", "I do not feel tired yet."]),
    ("I need help", ["I need help.", "I need assistance."]),
    ("no help now thanks", ["No, I don't need help now, thank you.",
                            "Thank you, but I don't need help at the moment."]),
    ("what time is my doctor appointment", ["What time is my doctor's appointment?",
                                            "At what time is my doctor's appointment?"]),
    # Preserve the breadth of the user's question despite the clock wording in 2932.
    ("when does the bus leave?", ["When does the bus leave?", "When does the bus depart?"]),
    ("thanks for the water", ["Thank you for the water.", "I appreciate the water."]),
    ("thanks", ["Thank you.", "I appreciate it."]),
])
def test_purpose_and_details(data, text, expected):
    result = engine.generate_suggestions(text, data)
    check(result, "success")
    assert result.suggestions == expected


@pytest.mark.parametrize("text", [
    "window", "hot cold cup coffee", "cup glass water", "hot cup", "my father call",
    "I need help?", "water hot cup?",
    "call sister", "what time doctor appointment", "please call", "open close window",
])
def test_clarification(data, text):
    check(engine.generate_suggestions(text, data), "ambiguous")


@pytest.mark.parametrize("text", [
    "", "  \t\n ", "?!", "please polish telescope", "please bring two blankets",
    "what is a telescope?", "water hot cup??",
    "turn heat down please", "don't call my sister", "don\u2019t open window",
    "call my sister after lunch", "call my sister now", "call your father",
    "water in a hot cup", "my water is hot", "I don't want hot water",
    "thanks for hot water", "make hot coffee", "water hot bucket", "cup warm cocoa",
    "hot water glass", "glass coffee", "hot cup coffee please now",
    "open window and close door", "close window quietly", "close window when leaving",
    "I will call my sister", "I need help tomorrow", "I feel not very tired",
    "call my sister at 2:30", "1.5 cup water", "2-3 cups water", "open window, don't",
    "please open the window \U0001f559", "water cup because thirsty", "I might need help",
])
def test_no_unsafe_substitution(data, text):
    check(engine.generate_suggestions(text, data), "unsupported")


def subset(data, ids, keep=False):
    return [row for row in data if (row.entry_id[-4:] in ids) == keep]


@pytest.mark.parametrize("text, removed", [
    ("close window please", {"4659"}),
    ("water hot cup", {"3063", "4836"}),
    ("water hot cup", {"3276"}),
    ("water hot cup", {"3038", "4978", "1559"}),
    ("coffee warm cup", {"1429"}),
    ("cold water glass", {"0815"}),
    ("please call my sister", {"3791"}),
    ("no help now thanks", {"1647"}),
])
def test_removing_evidence(data, text, removed):
    check(engine.generate_suggestions(text, data), "success")
    check(engine.generate_suggestions(text, subset(data, removed)), "unsupported")


@pytest.mark.parametrize("ids", [{"3850"}, {"2504", "2932"}, {"0270", "3850"}])
def test_wrong_object_action_or_category(data, ids):
    check(engine.generate_suggestions("close window please", subset(data, ids, True)), "unsupported")


@pytest.mark.parametrize("changes", [
    {"intended_meaning": "Ask the listener to open the window."},
    {"original_sentence": "Do not close the window."},
    {"fragment": "open the window"},
    {"category": "social"},
])
def test_id_is_insufficient(data, changes):
    row, = subset(data, {"4659"}, True)
    check(engine.generate_suggestions("close window", [row]), "success")
    check(engine.generate_suggestions("close window", [replace(row, **changes)]), "unsupported")


@pytest.mark.parametrize("text", ["water hot cup", "window", "polish telescope", None])
def test_fresh_deterministic_results_and_no_mutation(data, text):
    before = deepcopy(data)
    a = engine.generate_suggestions(text, data)
    b = engine.generate_suggestions(text, tuple(reversed(data)))
    assert data == before
    assert (a.status, a.suggestions, a.message) == (b.status, b.suggestions, b.message)
    assert a.suggestions is not b.suggestions
    a.suggestions.append("Changed")
    assert "Changed" not in b.suggestions


@pytest.mark.parametrize("bad", [None, [], "invalid", [object()], [None]])
def test_resource_errors(bad):
    check(engine.generate_suggestions("I need help", bad), "error")


def test_invalid_arguments(data):
    check(engine.generate_suggestions(123, data), "error")
    for changes in ({"fragment": ""}, {"entry_id": "bad"}, {"source_id": "bad"}):
        check(engine.generate_suggestions("window", [replace(data[0], **changes)]), "error")


def test_safe_internal_failure(data, monkeypatch):
    def fail(_):
        raise RuntimeError("private path C:/private/user.txt call my sister")

    monkeypatch.setattr(engine, "_compose", fail)
    result = engine.generate_suggestions("call my sister", data)
    check(result, "error")
    assert all(word not in result.message for word in ("private", "sister", "RuntimeError", "C:/"))


@pytest.mark.parametrize("bad", [
    "Could you open the window?", "Could I have close the window, please?",
    "Could you close the window now?", "Could you not close the window?",
    "Could you close the window?", "could you close the window!",
])
def test_reject_corrupted_or_duplicate_candidate(data, monkeypatch, bad):
    monkeypatch.setattr(engine, "_compose", lambda _: ["Could you close the window?", bad])
    check(engine.generate_suggestions("close window", data), "unsupported")


@pytest.mark.parametrize("text, status", [
    ("I need help", "success"), ("window", "ambiguous"), ("", "unsupported"), (None, "error")
])
def test_timer_all_paths(data, monkeypatch, text, status):
    ticks = iter([100, 2_500_100])
    monkeypatch.setattr(engine.time, "perf_counter_ns", lambda: next(ticks))
    result = engine.generate_suggestions(text, data)
    check(result, status)
    assert result.elapsed_ms == 2.5


def test_validator_compatibility(data):
    validated = validate_fragments("  Please\tcall  my sister\n")
    assert validated.is_valid
    check(engine.generate_suggestions(validated.normalized_text, data), "success")


@pytest.mark.parametrize("text, phrase", [
    ("Could I have a cup of hot water, please?", "a cup of hot water"),
    ("Could I have a glass of cold water, please?", "a glass of cold water"),
    ("Could I have some water?", "some water"),
    ("May I have a cup of warm coffee?", "a cup of warm coffee"),
    ("Can I have a glass of water?", "a glass of water"),
    ("glass of water for me please", "a glass of water"),
])
def test_receipt_round_trip(data, text, phrase):
    result = engine.generate_suggestions(text, data)
    check(result, "success")
    for option in result.suggestions:
        assert phrase in option
        assert engine.generate_suggestions(option, data).suggestions == result.suggestions


@pytest.mark.parametrize("text, hint", [
    ("not hot water", "temperature"), ("not warm coffee", "temperature"),
    ("not cold water", "temperature"), ("warm cold cup water", "temperature"),
    ("window", "action"), ("glass cup coffee", "container"),
    ("what time is the doctor appointment", "whose"), ("I need help?", "question"),
])
def test_specific_guidance(data, text, hint):
    result = engine.generate_suggestions(text, data)
    check(result, "ambiguous")
    assert hint in result.message.lower()


@pytest.mark.parametrize("text", [
    "Could I have a cup of hot water tomorrow?", "Could I have a cup of hot water or tea?",
    "Could I have a cup of hot water, please, thank you?", "Could I have no water?",
    "Could I have a cup of coffee for you?", "Could I have a cup of iced water?",
    "Could I have two cups of water?", "glass of water for her please",
    "I don't want a cup of cold water", "I don't want you to get me juice",
    "do not turn off the TV", "don't make tea for me", "turn on the TV",
    "turn the heat off", "turn down the volume", "turn the radio up", "turn fan off",
    "please turn on the lights", "turn light on and turn TV off", "the light isn't working",
    "I will make tea for me", "please make tea for my sister", "get me two more blankets",
    "please call your sister", "I need your help getting up later", "no help later thanks",
    "I feel too tired", "I am very hot", "not very tired yet", "I feel cold because it is late",
    "get me some juice if you can", "I need help getting up unless I feel better",
    "thanks for turning the heat up", "thank you for your help yesterday",
    "the test is at noon", "your doctor’s appointment", "I want to be left alone",
    "Could I have a snack?!", "turn on the fan!!", "no visitors\u200b", "cup \u00b0 water",
    "please " * 5000 + "polish telescope", "x" * 100000,
])
def test_unconsumed_or_changed_meaning(data, text):
    # 3276 + 3063 license measured water. 3038 and 4703 license
    # distinct degree operators on gradable conditions.
    extended = {"Could I have two cups of water?": "two cups of water",
                "I feel too tired": "too tired", "I am very hot": "very hot"}
    result = engine.generate_suggestions(text, data)
    if text in extended:
        check(result, "success")
        assert all(extended[text] in option for option in result.suggestions)
    else:
        check(result, "unsupported")


@pytest.mark.parametrize("text, required", [
    ("Could you turn the heat up?", "turn up the heat"),
    ("turn on the heat", "turn on the heat"),
    ("switch the TV off", "turn off the TV"),
    ("turn the radio down please", "turn down the radio"),
    ("I don\u2019t want to be left alone", "don't want to be left"),
    ("what time is my doctor\u2019s appointment?", "my doctor's appointment"),
    ("Could you make tea for me?", "make tea for me"),
    ("thank you for helping me", "your help"),
    ("I need help getting up", "getting up"),
    ("please get me some juice", "get me some juice"),
])
def test_preserved_predicates(data, text, required):
    result = engine.generate_suggestions(text, data)
    check(result, "success")
    assert all(required in option for option in result.suggestions)


_COMPLETE = set("""
0067 0112 0270 0351 0373 0628 0815 0964 1064 1228 1647 1696 2012 2069
2329 2504 2724 2753 2856 2932 3038 3063 3276 3290 3323 3388 3486 3506
3569 3775 3791 3850 3954 4417 4626 4659 4703 4753 4836 4920
""".split())


def test_reference_fragment_audit(data):
    components = {"1429", "1559", "4978"}
    assert {r.entry_id[-4:] for r in data if engine._facts(r)} >= _COMPLETE | components
    # Reviewed V2 additions are a minimum, independent of the implementation index.
    additions = set("""
    0089 0105 0155 0225 0229 0283 0312 0369 0473 0523 0670 0681 0887 0942
    0983 1010 1449 1632 1754 1948 2019 2272 2517 2674 2805 2824 2838 3291
    3469 3494 3718 4096 4178 4834 4882 4978 5010
    """.split())
    assert {r.entry_id[-4:] for r in data if engine._facts(r)} >= additions | {"1898"}
    component_only = {"1429", "1559", "1898"}
    for row in data:
        supported = engine._facts(row) and row.entry_id[-4:] not in component_only
        expected = "success" if supported or row.entry_id[-4:] in (_COMPLETE | additions) else "unsupported"
        result = engine.generate_suggestions(row.fragment, data)
        check(result, expected)
        if expected == "success":
            meaning = engine._interpret(row.fragment, engine._collect_evidence(data))
            assert all(engine._read_output(s) == meaning.frame for s in result.suggestions)
            if meaning.purpose in ("action", "receive"):
                for option in result.suggestions:
                    assert engine.generate_suggestions(option, data).suggestions == result.suggestions


@pytest.mark.parametrize("ref", """
0112 0964 1064 1228 1696 2012 2069 2329 2724 2753 2856 3290 3323 3506 3569 3954 4626 4753 4836
""".split())
def test_new_reference_is_necessary(data, ref):
    row, = subset(data, {ref}, True)
    result = engine.generate_suggestions(row.fragment, data)
    check(result, "success")
    check(engine.generate_suggestions(row.fragment, subset(data, {ref})), "unsupported")
    for rows in ([row], list(reversed(data)), data):
        assert engine.generate_suggestions(row.fragment, rows).suggestions == result.suggestions
    for field in ("fragment", "intended_meaning", "original_sentence"):
        incompatible = replace(row, **{field: "Do not do that."})
        check(engine.generate_suggestions(row.fragment, [incompatible]), "unsupported")


def test_direction_and_irrelevant_evidence(data):
    on, = subset(data, {"3954"}, True)
    up, = subset(data, {"2856"}, True)
    check(engine.generate_suggestions("turn heat up", [on]), "unsupported")
    check(engine.generate_suggestions("turn heat on", [up]), "unsupported")
    check(engine.generate_suggestions("turn heat up", [replace(up, fragment=on.fragment)]), "unsupported")
    check(engine.generate_suggestions("turn heat up", [data[0]]), "unsupported")
    assert engine.generate_suggestions("turn heat up", [up]).suggestions == (
        engine.generate_suggestions("turn heat up", [data[0], up]).suggestions
    )


@pytest.mark.parametrize("field", ["fragment", "original_sentence", "intended_meaning"])
@pytest.mark.parametrize("bad", ["!!!", "abc\n", "x\ry", "abc\u2028", 123, None])
def test_appended_malformed_resource(data, field, bad):
    row = replace(data[0], entry_id="NV-REF-0001", source_id="sent_train_aac.txt:1",
                  fragment="Unique fragment", original_sentence="Unique sentence.")
    check(engine.generate_suggestions("close window", data + [replace(row, **{field: bad})]), "error")


@pytest.mark.parametrize("changes", [
    {"fragment": "SHUT, THE WINDOW!!!"}, {"original_sentence": "close THE window?"},
    {"category": "unknown"}, {"source_id": "sent_train_aac.txt:2"},
    {"entry_id": "NV-REF-5020", "source_id": "sent_train_aac.txt:5020"},
    {"entry_id": "NV-REF-4659", "source_id": "sent_train_aac.txt:4659"},
    {"category": None}, {"entry_id": 123}, {"source_id": 1},
])
def test_resource_invariants(data, changes):
    row = replace(data[0], entry_id="NV-REF-0001", source_id="sent_train_aac.txt:1",
                  fragment="Unique fragment", original_sentence="Unique sentence.")
    check(engine.generate_suggestions("close window", data + [row]), "success")
    check(engine.generate_suggestions("close window", data + [replace(row, **changes)]), "error")


@pytest.mark.parametrize("text, corrupt", [
    ("please call my sister", "Please call your sister."),
    ("please call my sister", "Please call my father."),
    ("close window", "Please close the door."),
    ("turn heat up", "Please turn on the heat."),
    ("turn off the TV", "Please turn on the TV."),
    ("I need help", "I do not need help."),
    ("no help now thanks", "Thank you, but I need help at the moment."),
    ("don't want to be left alone", "I want to be left by myself."),
    ("no visitors", "There should be visitors."),
    ("lights not working", "The lights work."),
    ("bring me another blanket", "Please bring me two blankets."),
    ("cold water glass", "May I have a glass of warm water?"),
    ("very tired", "I feel tired."),
    ("get me some juice", "Please get me some juice now."),
    ("thanks for the water", "May I have some water?"),
    ("what time is the test", "At what time is my doctor's appointment?"),
    ("please make tea for me", "Please make tea for me if possible."),
    ("need help getting up please", "I need assistance."),
    ("I need help", "I need"), ("thanks", "Thank you!"), ("thanks", "Thank you."),
    ("I am not tired yet", "I'm not tired yet."),
])
def test_second_option_must_retain_meaning(data, monkeypatch, text, corrupt):
    normal = engine.generate_suggestions(text, data)
    check(normal, "success")
    monkeypatch.setattr(engine, "_compose", lambda _: [normal.suggestions[0], corrupt])
    check(engine.generate_suggestions(text, data), "unsupported")


@pytest.mark.parametrize("signal", [KeyboardInterrupt, SystemExit])
def test_interrupts_propagate(data, monkeypatch, signal):
    def interrupt(_):
        raise signal

    monkeypatch.setattr(engine, "_collect_evidence", interrupt)
    with pytest.raises(signal):
        engine.generate_suggestions("thanks", data)


def test_malformed_sequences(data):
    for resource in (iter(data), {1: data[0]}, [data[0], None], (data[0], data[0])):
        check(engine.generate_suggestions("thanks", resource), "error")


def test_current_lighting_failure(data, monkeypatch):
    result = engine.generate_suggestions("lights not working", data)
    check(result, "success")
    assert result.suggestions == ["The lights are not working.", "The lights aren't functioning."]
    for wrong in ("The lights don't work.", "The lights weren't working.", "The lights are working."):
        monkeypatch.setattr(engine, "_compose", lambda _: [result.suggestions[0], wrong])
        check(engine.generate_suggestions("lights not working", data), "unsupported")
