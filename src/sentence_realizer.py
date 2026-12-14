"""Controlled realization and a separate, output-only inverse grammar."""
import re

from src.semantic_parser import Frame, request


def _join(*parts):
    return " ".join(x for x in parts if x)


def compose(meaning):
    f = meaning.frame
    if f.purpose == "action":
        if f.action == "turn":
            p = f"turn {f.modifier} the {f.obj}"
        elif f.action == "call":
            p = f"call {f.owner} {f.relation}"
        elif f.action in ("get", "bring"):
            p = f"{f.action} me {f.quantity} {f.obj}"
        elif f.action == "help":
            p = _join("help me", {"shopping": "with shopping", "getting up": "get up", "": ""}[f.obj])
        elif f.action in ("open", "close"):
            p = f"{f.action} the {f.obj}"
        else:
            p = {"make": "make tea for me", "watch": "watch our children",
                 "care": "take care of the children", "sit": "sit down"}[f.action]
        return [f"Could you {p}?", f"Please {p}."]
    if f.purpose == "receive":
        unit = f.unit
        if unit:
            if f.quantity not in ("a", "one", "1", "another"):
                unit += "es" if unit == "glass" else "s"
            unit += " of"
        p = _join(f.quantity, "more" if f.additional and f.quantity != "another" else "",
                  unit, f.temperature, f.obj)
        return [f"Could I have {p}, please?", f"May I have {p}?"]
    if f.purpose == "state":
        p = _join(f.intensity, f.obj, f.time)
        if f.negative:
            return [f"I am not {p}.", f"I do not feel {p}."]
        return [f"I am {p}.", f"I feel {p}."]
    if f.purpose == "ambient":
        p = _join(f.intensity, f.obj)
        return [f"It is {p} here.", f"Here, it is {p}."]
    if f.purpose == "assistance":
        suffix = {"getting up": " getting up", "shopping": " with shopping", "": ""}[f.obj]
        if f.modifier == "please":
            suffix += ", please"
        return [f"I {f.modality} {noun}{suffix}." for noun in ("help", "assistance")]
    if f.purpose == "gratitude":
        p = _join(f.owner, f.obj)
        return [f"Thank you for {p}.", f"I appreciate {p}."] if p else ["Thank you.", "I appreciate it."]
    if f.purpose == "meeting":
        start = {"let": "Let's", "can": "Can we", "shall": "Shall we"}[f.modality]
        return [_join(start, verb, f.location, f.time, f.duration) + ("?" if f.question else ".")
                for verb in ("meet", "meet up")]
    if f.purpose == "appointment":
        return [_join("I have", noun, f.time) + "." for noun in
                ("a doctor's appointment", "an appointment with the doctor")]
    if f.purpose == "question":
        if f.question == "wellbeing":
            p = _join(f.owner, f.relation) or "you"
            verb = "are" if f.relation in ("", "children") else "is"
            return [f"How {verb} {p}?", f"How {verb} {p} doing?"]
        if f.question == "where":
            p = _join(f.owner, f.relation, f.obj)
            return [f"Where is {p}?", f"Where is {p} located?"]
        if f.question == "why":
            return [f"Why are you {f.obj}?", f"Why do you feel {f.obj}?"]
        if f.question in ("when", "clock"):
            lead = "When" if f.question == "when" else "What time"
            if f.action == "depart":
                return [f"{lead} does the bus {verb}?" for verb in ("leave", "depart")]
            if f.action == "return":
                return [f"{lead} will you {verb}?" for verb in ("return", "be back")]
            if f.question == "when":
                if f.obj == "test":
                    return ["When is the test?", "When is the test scheduled?"]
                if f.obj == "doctor's appointment":
                    return ["When is my doctor's appointment?", "When is my appointment with the doctor?"]
                if f.obj == "party":
                    return ["When is tomorrow's party?", "When is the party tomorrow?"]
                return []
            p = _join(f.owner or "the", f.obj, f.time)
            return [f"What time is {p}?", f"At what time is {p}?"]
        return {
            "menu": ["What is for lunch?", "What is being served for lunch?"],
            "ready": ["Is lunch almost ready?", "Is lunch nearly ready?"],
            "availability": ["What time works for you?", "What time is good for you?"],
        }[f.question]
    if f.purpose == "desire":
        p = "eat lunch now" if f.action == "eat" else "meet with you"
        return [f"I {f.modality} to {p}.", f"What I {f.modality} is to {p}."]
    if f.purpose == "greet":
        return ["Good morning!", "I wish you a good morning."] if f.time else ["Hello there!", "Hi there!"]
    return {
        "decline": ["No, thank you.", "Thank you, but I'll pass."],
        "offer": ["Would you like some ice cream?", "Would you care for some ice cream?"],
        "refuse": ["No, I don't need help now, thank you.",
                   "Thank you, but I don't need help at the moment."],
        "exclude": ["Visitors should not come.", "There should be no visitors."],
        "fault": ["The lights are not working.", "The lights aren't functioning."],
        "alone": ["I don't want to be left alone.", "I don't want to be left by myself."],
        "hear": ["I cannot hear the TV.", "I cannot hear the television."],
        "sleep": ["I need sleep now.", "I need to sleep now."],
        "happy": ["I am happy for you.", "I feel happy for you."],
        "need": ["I only need one more pillow.", "I just need another pillow."],
    }.get(f.purpose, [])


# These productions accept only the output language. They do not call the input
# parser or inspect the intended frame. A full Frame comparison follows decoding.
def _read_action(p):
    m = re.fullmatch(r"turn (up|down|on|off) the (TV|fan|heat|air conditioner|light|volume|radio)", p)
    if m:
        return request("turn", modifier=m[1], obj=m[2])
    m = re.fullmatch(r"(open|close) the (door|window)", p)
    if m:
        return request(m[1], obj=m[2])
    m = re.fullmatch(r"call my (sister|father|husband)", p)
    if m:
        return request("call", owner="my", relation=m[1])
    m = re.fullmatch(r"(get|bring) me (a|another|some) (blanket|juice|hairbrush)", p)
    if m:
        return request(m[1], beneficiary="speaker", quantity=m[2], additional=m[2] == "another", obj=m[3])
    m = re.fullmatch(r"help me(?: (get up)| with (shopping))?", p)
    if m:
        return request("help", obj="getting up" if m[1] else m[2] or "", beneficiary="speaker")
    return {
        "make tea for me": request("make", beneficiary="speaker", obj="tea"),
        "sit down": request("sit", modifier="down"),
        "watch our children": request("watch", owner="our", obj="children"),
        "take care of the children": request("care", obj="children"),
    }.get(p)


def _read_drink(p):
    if p == "a snack":
        return Frame("receive", beneficiary="speaker", modality="request", quantity="a", obj="snack")
    simple = re.fullmatch(r"(?:(some) )?(?:(warm|hot|cold) )?(water|coffee)", p)
    if simple:
        return Frame("receive", beneficiary="speaker", modality="request", quantity=simple[1] or "",
                     temperature=simple[2] or "", obj=simple[3])
    m = re.fullmatch(r"(a|another|one|two|three|four|five|six|seven|eight|nine|ten|[1-9][0-9]?)"
                     r"( more)? (cup|cups|glass|glasses) of "
                     r"(?:(hot|warm|cold) )?(coffee|water)", p)
    if m and (m[1] in ("one", "1", "a", "another")) == (m[3] in ("cup", "glass")):
        if m[2] and m[1] in ("a", "another"):
            return
        return Frame("receive", beneficiary="speaker", modality="request", quantity=m[1],
                     additional=bool(m[2] or m[1] == "another"), obj=m[5], temperature=m[4] or "",
                     unit="cup" if m[3].startswith("cup") else "glass")


def _read_question(s):
    m = re.fullmatch(r"How (?:is your (mother|father)|are your (children)|are (you))(?: doing)?\?", s)
    if m:
        if m[3]:
            return Frame("question", question="wellbeing", actor="listener")
        return Frame("question", question="wellbeing", actor="relative", owner="your", relation=m[1] or m[2])
    m = re.fullmatch(r"Where is (?:(my) sister|(your) bathroom)(?: located)?\?", s)
    if m:
        return Frame("question", question="where", actor="target", owner=m[1] or m[2],
                     relation="sister" if m[1] else "", obj="bathroom" if m[2] else "")
    m = re.fullmatch(r"Why (?:are you|do you feel) (happy|sad)\?", s)
    if m:
        return Frame("question", question="why", actor="listener", obj=m[1])
    m = re.fullmatch(r"(When|What time|At what time) is (.+)\?", s)
    if m:
        kind = "when" if m[1] == "When" else "clock"
        event = m[2]
        if kind == "when":
            event = {"the test scheduled": "the test",
                     "my appointment with the doctor": "my doctor's appointment",
                     "tomorrow's party": "the party tomorrow"}.get(event, event)
        if event == "the test":
            return Frame("question", question=kind, actor="event", obj="test")
        if event == "my doctor's appointment":
            return Frame("question", question=kind, actor="event", owner="my", obj="doctor's appointment")
        if event == "the party tomorrow":
            return Frame("question", question=kind, actor="event", obj="party", time="tomorrow")
    m = re.fullmatch(r"(When|What time) does the bus (?:leave|depart)\?", s)
    if m:
        return Frame("question", question="when" if m[1] == "When" else "clock",
                     actor="bus", action="depart")
    m = re.fullmatch(r"(When|What time) will you (?:return|be back)\?", s)
    if m:
        return Frame("question", question="when" if m[1] == "When" else "clock",
                     actor="listener", action="return", tense="future")
    if re.fullmatch(r"What time (?:works for|is good for) you\?", s):
        return Frame("question", question="availability", actor="listener")
    if re.fullmatch(r"Is lunch (?:nearly|almost) ready\?", s):
        return Frame("question", question="ready", obj="lunch", actor="meal", modifier="almost")
    if re.fullmatch(r"What is (?:being served )?for lunch\?", s):
        return Frame("question", question="menu", obj="lunch", actor="meal")


def read_output(s):
    if not isinstance(s, str) or not re.fullmatch(r"[A-Z][A-Za-z0-9 ,:'-]+[.!?]", s):
        return
    m = re.fullmatch(r"Could you (.+)\?|Please (.+)\.", s)
    if m:
        return _read_action(m[1] or m[2])
    m = re.fullmatch(r"Could I have (.+), please\?|May I have (.+)\?", s)
    if m:
        return _read_drink(m[1] or m[2])
    m = re.fullmatch(r"(Can we|Shall we|Let's) meet(?: up)?( at the park)?"
                     r"( today| at [0-9:]+(?: am| pm)?| in half an hour)?([.?])", s)
    if m and (m[1] == "Let's") == (m[4] == "."):
        when = (m[3] or "").strip()
        return Frame("meeting", actor="both", action="meet", tense="future",
                     modality={"Can we": "can", "Shall we": "shall", "Let's": "let"}[m[1]],
                     question="yes/no" if m[4] == "?" else "", location=(m[2] or "").strip(),
                     time="" if when.startswith("in ") else when, duration=when if when.startswith("in ") else "")
    if re.fullmatch(r"Would you (?:like|care for) some ice cream\?", s):
        return Frame("offer", obj="ice cream", beneficiary="listener", modality="offer", question="yes/no")
    if s.endswith("?"):
        return _read_question(s)
    m = re.fullmatch(r"I have (?:a doctor's appointment|an appointment with the doctor)( next Tuesday morning)?\.", s)
    if m:
        return Frame("appointment", action="have", obj="doctor's appointment", time=(m[1] or "").strip())
    m = re.fullmatch(r"I (am|feel|am not|do not feel) (?:(too|very) )?(cold|hot|warm|tired|happy|sad)( yet)?\.", s)
    if m:
        neg = "not" in m[1]
        return Frame("state", obj=m[3], negative=neg, scope="state" if neg else "",
                     intensity=m[2] or "", time="yet" if m[4] else "")
    m = re.fullmatch(r"(?:It is (?:(too|very) )?hot here|Here, it is (?:(too|very) )?hot)\.", s)
    if m:
        return Frame("ambient", actor="environment", obj="hot", location="here", intensity=m[1] or m[2] or "")
    m = re.fullmatch(r"I (need|want|would like) (?:help|assistance)(?: (getting up)| with (shopping))?(, please)?\.", s)
    if m:
        return Frame("assistance", beneficiary="speaker", action="help", modality=m[1],
                     modifier="please" if m[4] else "", obj=m[2] or m[3] or "")
    m = re.fullmatch(r"(?:What I (would like|want) is|I (would like|want)) to (eat lunch now|meet with you)\.", s)
    if m:
        if m[3].startswith("eat"):
            return Frame("desire", modality=m[1] or m[2], action="eat", obj="lunch", time="now")
        return Frame("desire", modality=m[1] or m[2], action="meet", obj="you")
    if s in ("Thank you.", "I appreciate it."):
        return Frame("gratitude")
    m = re.fullmatch(r"(?:Thank you for|I appreciate) (your )?(help|kindness|get-well wishes|everything|the water|the fruit basket)\.", s)
    if m:
        return Frame("gratitude", obj=m[2], owner="your" if m[1] else "")
    for pattern, frame in _FIXED:
        if re.fullmatch(pattern, s):
            return frame


_FIXED = (
    (r"Hello there!|Hi there!", Frame("greet")),
    (r"Good morning!|I wish you a good morning\.", Frame("greet", time="morning")),
    (r"No, thank you\.|Thank you, but I'll pass\.", Frame("decline", negative=True, scope="offer")),
    (r"No, I don't need help now, thank you\.|Thank you, but I don't need help at the moment\.",
     Frame("refuse", obj="help", negative=True, scope="need", time="now")),
    (r"Visitors should not come\.|There should be no visitors\.", Frame("exclude", actor="visitors", negative=True, scope="come")),
    (r"The lights (?:are not working|aren't functioning)\.",
     Frame("fault", actor="lights", negative=True, scope="working", tense="present progressive")),
    (r"I don't want to be left (?:alone|by myself)\.",
     Frame("alone", negative=True, scope="want", modality="want", action="be left", modifier="alone")),
    (r"I cannot hear the (?:TV|television)\.",
     Frame("hear", modality="ability", action="hear", obj="TV", negative=True, scope="ability")),
    (r"I need (?:to )?sleep now\.", Frame("sleep", action="sleep", modality="need", time="now")),
    (r"I (?:am|feel) happy for you\.", Frame("happy", obj="happy", beneficiary="listener")),
    (r"I (?:only need one more|just need another) pillow\.",
     Frame("need", obj="pillow", additional=True, quantity="one", modifier="only", modality="need")),
)
