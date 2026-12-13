"""Bounded, deterministic sentence suggestions from supplied NeuroVocal references."""

from collections.abc import Sequence
from dataclasses import dataclass
import re
import time
from typing import Literal
import unicodedata

from src.dataset_loader import CATEGORIES, DATASET_HEADER, DatasetEntry, dataset_text_key


@dataclass
class SuggestionResult:
    status: Literal["success", "unsupported", "ambiguous", "error"]
    suggestions: list[str]
    message: str | None
    elapsed_ms: float


@dataclass(frozen=True)
class _Meaning:
    purpose: str
    phrase: str
    evidence: tuple[DatasetEntry, ...]


# Reviewed source relationships. Match all three texts together, never an ID or
# a bag of words. New corpus wording needs review before it can provide evidence.
def _relationships():
    for obj in ("door", "window"):
        yield ("household", f"shut the {obj}", f"Close the {obj}.",
               f"Ask the listener to close the {obj}.", f"close the {obj}")
    yield ("household", "window open please", "Can you open the window?",
           "Ask the listener to open the window.", "open the window")
    for person in ("sister", "father"):
        yield ("family_communication", f"call my {person} please", f"Can you call my {person}?",
               f"Ask the listener to call the speaker's {person}.", f"call my {person}")
    yield ("family_communication", "call my husband", "Call my husband.",
           "Ask the listener to call the speaker's husband.", "call my husband")
    for state in ("tired", "very tired"):
        yield ("comfort", f"I feel {state}", f"I am {state}.",
               f"Say the speaker is {state}.", state)
    yield ("comfort", "I feel cold", "I am cold.", "Say the speaker feels cold.", "cold")
    yield ("comfort", "hot here", "It is hot.", "Say the surrounding conditions are hot.", "hot")
    yield ("comfort", "hot here, open window", "It's hot, open window.",
           "Say it is hot and ask for a window to be opened.", "hot")
    yield ("comfort", "I feel too hot", "I'm too hot.",
           "Say the speaker feels excessively hot.", "too hot")
    yield ("comfort", "I am warm, need air conditioning", "I am warm and need air conditioning please.",
           "Say the speaker feels warm and requests air conditioning.", "warm")
    yield ("comfort", "I am not tired yet", "I am not tired yet.",
           "Say the speaker is not yet tired.", "not tired yet")
    yield ("comfort", "please get me a blanket", "Can you get me a blanket please?",
           "Ask the listener to get a blanket for the speaker.", "get me a blanket")
    yield ("comfort", "please bring me another blanket", "Please bring another blanket for me.",
           "Request an additional blanket for the speaker.", "bring me another blanket")
    yield ("food_drink", "may I have some water please", "Can I have some water please?",
           "Ask for some water.", "water")
    yield ("food_drink", "may I have a cup of coffee", "Can I have a cup of coffee?",
           "Request a cup of coffee.", "cup", "coffee")
    yield ("food_drink", "glass of water for me please", "Can I have a glass of water?",
           "Request a glass of water.", "glass", "water")
    yield ("food_drink", "thanks for the water", "Thanks for the water!",
           "Thank the listener for the water.", "thanks water")
    yield ("personal_assistance", "need help", "I need help.",
           "Say the speaker needs help.", "need help")
    yield ("personal_assistance", "no help now thanks", "No, I don't need help now, thanks.",
           "Politely decline help at the present time.", "decline help")
    yield ("social", "thanks", "Thank you.", "Thank the listener.", "thanks")
    yield ("scheduling", "what time is my doctor appointment", "What time is my doctor's appointment?",
           "Ask the time of the speaker's doctor appointment.", "my doctor's appointment")
    yield ("scheduling", "when does the bus leave", "What time does the bus leave?",
           "Ask for the bus departure time.", "bus departure")


_REVIEWED = {(cat, frag, sentence, annotation): facts
             for cat, frag, sentence, annotation, *facts in _relationships()}


# For additional families, review the annotation once and independently parse
# both source expressions. No output sentences are stored in this index.
_ANNOTATIONS = {
    ("food_drink", "Ask for a snack."): "a snack",
    ("food_drink", "Ask the listener to get juice for the speaker."): "get me some juice",
    ("food_drink", "Ask the listener to make tea for the speaker."): "make tea for me",
    ("personal_assistance", "Ask the listener for help getting up."): "getting up",
    ("personal_assistance", "Thank the listener for their help."): "your help",
    ("social", "Thank the listener for everything."): "everything",
    ("social", "Thank the listener for the fruit basket."): "the fruit basket",
    ("social", "Say that visitors should not come in the current context."): "no visitors",
    ("comfort", "Say the speaker does not want to be left alone."): "not left alone",
    ("household", "Report that the lights are not working."): "lights not working",
    ("household", "Request an increase in heat."): "turn up the heat",
    ("household", "Ask the listener to increase the volume."): "turn up the volume",
    ("household", "Ask the listener to lower the radio volume."): "turn down the radio",
    ("household", "Ask the listener to switch off the television."): "turn off the TV",
    ("scheduling", "Ask when the test takes place."): "the test",
}
for _device in ("fan", "heat", "light"):
    _ANNOTATIONS["household", f"Request that the {_device} be turned on."] = f"turn on the {_device}"


def _facts(row):
    key = (row.category, row.fragment, row.original_sentence, row.intended_meaning)
    if key in _REVIEWED:
        return _REVIEWED[key]
    fact = _ANNOTATIONS.get((row.category, row.intended_meaning))
    if fact:
        provisional = {fact: row}
        try:
            fragment = _interpret(row.fragment, provisional)
            sentence = _interpret(row.original_sentence, provisional)
        except _Ambiguous:
            return ()
        if fragment and sentence == fragment:
            return (fact,)
    return ()


def _collect_evidence(dataset):
    if not isinstance(dataset, Sequence) or not dataset:
        raise ValueError
    evidence = {}
    seen = set()
    fragments, sentences = set(), set()
    for row in dataset:
        if not isinstance(row, DatasetEntry):
            raise TypeError
        for name in DATASET_HEADER:
            value = getattr(row, name)
            if not isinstance(value, str) or not value.strip() or value.splitlines() != [value]:
                raise ValueError
        for text, keys in ((row.fragment, fragments), (row.original_sentence, sentences)):
            key = dataset_text_key(text)
            if not key or key in keys:
                raise ValueError
            keys.add(key)
        if not dataset_text_key(row.intended_meaning):
            raise ValueError
        source = re.fullmatch(r"sent_train_aac\.txt:([1-9][0-9]*)", row.source_id)
        if (not source or int(source[1]) > 5019 or row.entry_id != f"NV-REF-{int(source[1]):04d}"
                or row.category not in CATEGORIES or row.entry_id in seen):
            raise ValueError
        seen.add(row.entry_id)
        for fact in _facts(row):
            evidence.setdefault(fact, row)
    return evidence


class _Ambiguous(Exception):
    """The speaker must resolve competing details or roles."""


_GUIDANCE = {
    "action": "Please specify the action, such as open or close.",
    "call": "Please say who should call whom.",
    "temperature": "Please choose one drink temperature.",
    "negative": "Do you want a different temperature or no drink?",
    "vessel": "Please name one drink and one container.",
    "owner": "Whose appointment do you mean?",
    "question": "Please clarify whether you are asking a question or making a statement.",
}


# Full matches keep extra clauses, unknown words and negation from disappearing.
_ACTION = (
    r"(?:(?:please|can you|could you) )?"
    r"(?:(open|shut|close) (?:the )?(window|door)|call my (sister|father|husband)"
    r"|(get me a blanket|bring me another blanket))(?:,? please)?"
)
_DRINKS = {"coffee", "water"}
_VESSELS = {"cup", "glass"}
_TEMPS = {"hot", "cold", "warm"}


def _interpret(text, evidence):
    text = unicodedata.normalize("NFC", " ".join(text.split())).replace("’", "'").lower()
    body = text[:-1].rstrip() if text.endswith((".", "!", "?")) else text
    meaning = _parse_body(body, evidence)
    # A question mark can change the purpose of a known statement or fragment.
    if meaning and text.endswith("?") and meaning.purpose not in ("time", "bus"):
        if not body.startswith(("can you ", "could you ", "will you ", "may i have ",
                                "can i have ", "could i have ")):
            raise _Ambiguous("question")
    return meaning


def _parse_body(body, evidence):
    def supported(purpose, phrase, *facts):
        if all(fact in evidence for fact in facts):
            return _Meaning(purpose, phrase, tuple(evidence[f] for f in facts))
        return None

    if re.fullmatch(r"what time (?:is )?my doctor(?:'s)? appointment", body):
        return supported("time", "my doctor's appointment", "my doctor's appointment")
    if re.fullmatch(r"(?:what time|at what time) is the test", body):
        return supported("time", "the test", "the test")
    if body in ("when does the bus leave", "what time does the bus leave"):
        return supported("bus", "bus departure", "bus departure")
    if re.fullmatch(r"what time (?:is )?(?:the )?doctor(?:'s)? appointment", body):
        raise _Ambiguous("owner")

    if body in ("no help now thanks", "no, i don't need help now, thanks",
                "i don't need help now thanks", "no help now, thanks"):
        return supported("refuse", "help now", "decline help")
    gratitude = re.fullmatch(r"(?:thanks|thank you)(?: for (the water|your help|helping me|"
                             r"(?:the )?fruit basket|everything))?", body)
    if gratitude:
        reason = gratitude[1] or ""
        reason = {"helping me": "your help", "fruit basket": "the fruit basket"}.get(reason, reason)
        fact = {"": "thanks", "the water": "thanks water"}.get(reason, reason)
        return supported("gratitude", reason, fact)
    if body == "no visitors":
        return supported("exclude", "visitors", "no visitors")
    if re.fullmatch(r"(?:i )?(?:don't|do not) want to be left (?:alone|by myself)", body):
        return supported("preference", "not left alone", "not left alone")
    if re.fullmatch(r"(?:the )?lights (?:are )?not working", body):
        return supported("fault", "lights not working", "lights not working")
    if re.fullmatch(r"(?:i )?need (?:help|assistance) getting up(?:,? please)?", body):
        return supported("need", "help getting up", "getting up")
    if body in ("i need help", "need help"):
        return supported("need", "help", "need help")
    if body in ("i am not tired yet", "i'm not tired yet", "not tired yet"):
        return supported("negative", "not tired yet", "not tired yet")
    state = re.fullmatch(r"(?:(?:i feel|i am|i'm) (cold|too hot|very tired|tired)|(very tired|tired))", body)
    if state:
        phrase = state[1] or state[2]
        return supported("state", phrase, phrase)

    action = re.fullmatch(_ACTION, body)
    if action:
        verb, obj, person, blanket = action.groups()
        if verb:
            phrase = f"{'close' if verb == 'shut' else verb} the {obj}"
        elif person:
            phrase = f"call my {person}"
        else:
            phrase = blanket
        return supported("action", phrase, phrase)
    if body == "window open please":
        return supported("action", "open the window", "open the window")
    phrase = _additional_action(body)
    if phrase:
        return supported("action", phrase, phrase)
    if re.fullmatch(r"(?:please )?(?:call(?: (?:sister|father|husband))?|"
                    r"my (?:sister|father|husband) call)", body):
        raise _Ambiguous("call")
    if re.fullmatch(r"(?:please )?(?:window|door|open close window|close open window)", body):
        raise _Ambiguous("action")

    return _beverage(body, supported)


def _additional_action(body):
    request = re.fullmatch(r"(?:(?:please|can you|could you|will you) )?(.+?)(?:,? please)?", body)
    if not request:
        return None
    predicate = request[1]
    if predicate == "get me some juice":
        return predicate
    if re.fullmatch(r"make (?:some )?tea for me", predicate):
        return "make tea for me"
    if predicate == "lower the radio":
        return "turn down the radio"
    device = r"(?:the )?(heat|volume|radio|tv|fan|light)"
    for order in (rf"(up|down|on|off) {device}", rf"{device} (up|down|on|off)"):
        match = re.fullmatch(r"(turn|switch) " + order, predicate)
        if match:
            verb, first, second = match.groups()
            direction, obj = (first, second) if first in ("up", "down", "on", "off") else (second, first)
            if verb == "switch" and direction in ("up", "down"):
                return None
            return f"turn {direction} the {'TV' if obj == 'tv' else obj}"
    return None


def _beverage(body, supported):
    # Explicit receipt grammar fixes attachment. Other prose cannot enter the
    # unordered convention, including preparation, descriptions and refusals.
    if re.fullmatch(r"not (?:hot|warm|cold) (?:water|coffee)", body):
        raise _Ambiguous("negative")
    receipt = re.fullmatch(r"(?:may|can|could) i have (.+?)(?:,? please)?", body)
    if receipt:
        body = receipt[1]
        if body == "some water":
            return supported("receive", body, "water")
        if body == "a snack":
            return supported("receive", body, body)
    elif re.fullmatch(r"(?:a )?(?:cup|glass) of (?:(?:hot|warm|cold) )?"
                      r"(?:water|coffee) for me(?:,? please)?", body):
        body = body.split(" for me")[0].removeprefix("a ")
        body = "a " + body
    noun = re.fullmatch(r"a (cup|glass) of (?:(hot|cold|warm) )?(water|coffee)", body)
    if noun:
        vessel, temp, drink = noun.groups()
    elif not receipt:
        words = body.split()
        tokens = set(words)
        if not words or tokens - (_DRINKS | _VESSELS | _TEMPS):
            return None
        drinks, vessels, temps = tokens & _DRINKS, tokens & _VESSELS, tokens & _TEMPS
        if len(temps) > 1:
            raise _Ambiguous("temperature")
        if len(tokens) != len(words) or len(drinks) != 1 or len(vessels) != 1:
            raise _Ambiguous("vessel")
        drink, vessel, temp = next(iter(drinks)), next(iter(vessels)), next(iter(temps), None)
    else:
        return None

    # Reviewed convention: temperature describes the drink. Do not generalize
    # comfort vocabulary to arbitrary liquids, vessels or hot glass requests.
    if vessel == "glass" and (temp == "hot" or drink != "water"):
        return None
    facts = [drink, vessel]
    if temp:
        facts.append(temp)
    phrase = f"a {vessel} of " + (f"{temp} " if temp else "") + drink
    return supported("receive", phrase, *facts)


def _compose(meaning):
    p = meaning.phrase
    match meaning.purpose:
        case "receive":
            return [f"Could I have {p}, please?", f"May I have {p}?"]
        case "action":
            return [f"Could you {p}?", f"Please {p}."]
        case "state":
            return [f"I am {p}.", f"I feel {p}."]
        case "negative":
            return ["I am not tired yet.", "I do not feel tired yet."]
        case "need":
            if p == "help getting up":
                return ["I need help getting up, please.", "I need assistance getting up, please."]
            return ["I need help.", "I need assistance."]
        case "exclude":
            return ["Visitors should not come.", "There should be no visitors."]
        case "preference":
            return ["I don't want to be left alone.", "I don't want to be left by myself."]
        case "fault":
            return ["The lights are not working.", "The lights aren't functioning."]
        case "refuse":
            return ["No, I don't need help now, thank you.",
                    "Thank you, but I don't need help at the moment."]
        case "gratitude":
            if p:
                return [f"Thank you for {p}.", f"I appreciate {p}."]
            return ["Thank you.", "I appreciate it."]
        case "time":
            return [f"What time is {p}?", f"At what time is {p}?"]
        case "bus":
            return ["When does the bus leave?", "What time does the bus leave?"]
        case _:
            return []


# Independently read the rendered sentence back into a purpose and predicate.
# Full matches check role, polarity, tense and punctuation as well as content.
# This grammar only verifies the supported forms, not general English meaning.
def _read_output(sentence):
    m = re.fullmatch(r"Could I have (.+), please\?|May I have (.+)\?", sentence)
    if m:
        return "receive", m[1] or m[2]
    m = re.fullmatch(r"Could you (.+)\?|Please (.+)\.", sentence)
    if m:
        return "action", m[1] or m[2]
    m = re.fullmatch(r"I (?:am|feel) (cold|too hot|(?:very )?tired)\.", sentence)
    if m:
        return "state", m[1]
    if re.fullmatch(r"I (?:am not|do not feel) tired yet\.", sentence):
        return "negative", "not tired yet"
    if re.fullmatch(r"I need (?:assistance|help)\.", sentence):
        return "need", "help"
    if re.fullmatch(r"I need (?:help|assistance) getting up, please\.", sentence):
        return "need", "help getting up"
    if re.fullmatch(r"Visitors should not come\.|There should be no visitors\.", sentence):
        return "exclude", "visitors"
    if re.fullmatch(r"I don't want to be left (?:alone|by myself)\.", sentence):
        return "preference", "not left alone"
    if re.fullmatch(r"The lights (?:are not working|aren't functioning)\.", sentence):
        return "fault", "lights not working"
    if re.fullmatch(r"No, I don't need help now, thank you\.|"
                    r"Thank you, but I don't need help at the moment\.", sentence):
        return "refuse", "help now"
    if sentence in ("Thank you.", "I appreciate it."):
        return "gratitude", ""
    m = re.fullmatch(r"(?:Thank you for|I appreciate) (the water|your help|the fruit basket|everything)\.", sentence)
    if m:
        return "gratitude", m[1]
    m = re.fullmatch(r"(?:What time|At what time) is (.+)\?", sentence)
    if m:
        return "time", m[1]
    if re.fullmatch(r"(?:When|What time) does the bus leave\?", sentence):
        return "bus", "bus departure"
    return None


def _verified_options(meaning):
    options = []
    seen = set()
    for sentence in _compose(meaning):
        if _read_output(sentence) != (meaning.purpose, meaning.phrase):
            continue
        key = sentence.lower().replace("don't", "do not").replace("i'm", "i am")
        key = " ".join(re.findall(r"\w+", key))
        if key not in seen:
            options.append(sentence)
            seen.add(key)
    return options[:3]


def generate_suggestions(
    fragments: str,
    dataset: Sequence[DatasetEntry],
) -> SuggestionResult:
    """Use current validated text. The app must still block invalid input first."""
    start = time.perf_counter_ns()

    def finish(status, message=None, options=None):
        result = SuggestionResult(status, options if options is not None else [], message, 0.0)
        result.elapsed_ms = (time.perf_counter_ns() - start) / 1_000_000
        return result

    try:
        if not isinstance(fragments, str):
            raise TypeError
        evidence = _collect_evidence(dataset)
        if not any(c.isalnum() for c in fragments):
            return finish("unsupported", "Please type a few words about what you want to say.")
        meaning = _interpret(fragments, evidence)
        if meaning:
            options = _verified_options(meaning)
            if len(options) >= 2:
                return finish("success", options=options)
        return finish("unsupported", "I couldn't create reliable suggestions. Try rewording the message.")
    except _Ambiguous as issue:
        return finish("ambiguous", _GUIDANCE[issue.args[0]])
    except Exception:
        # Do not expose communication text, resource details or tracebacks.
        return finish("error", "Suggestions are unavailable. Please try again or reload the app.")
