"""Bounded English grammar. Every accepted rule consumes the entire utterance."""
from dataclasses import dataclass
import re
import unicodedata

from src.dataset_loader import DatasetEntry


@dataclass(frozen=True)
class Frame:
    purpose: str
    actor: str = "speaker"
    addressee: str = "listener"
    beneficiary: str = ""
    action: str = ""
    obj: str = ""
    relation: str = ""
    owner: str = ""
    negative: bool = False
    scope: str = ""
    modality: str = ""
    tense: str = "present"
    quantity: str = ""
    unit: str = ""
    additional: bool = False
    temperature: str = ""
    intensity: str = ""
    modifier: str = ""
    time: str = ""
    duration: str = ""
    location: str = ""
    question: str = ""


@dataclass(frozen=True)
class Meaning:
    frame: Frame
    consumed: tuple[str, ...]
    evidence: tuple[DatasetEntry, ...]

    @property
    def purpose(self):
        return self.frame.purpose


class Ambiguous(Exception):
    """Unfilled essential slots and competing readings never become Frames."""


GUIDANCE = {
    "action": "Please specify the action, such as open or close.",
    "call": "Please say who should call whom.",
    "intent": "Are you requesting an action or asking about future plans?",
    "temperature": "Please choose one drink temperature.",
    "negative": "Do you want a different temperature or no drink?",
    "vessel": "Please name one drink and one container.",
    "owner": "Whose appointment do you mean?",
    "question": "Please clarify whether you are asking a question or making a statement.",
    "person": "Please specify which person you mean.",
    "object": "Please name the item you mean.",
    "direction": "Please specify one direction or setting for the device.",
    "meeting": "Please complete the meeting time or place.",
    "state": "Please clarify how you feel.",
}


def request(action, **slots):
    return Frame("action", actor="listener", action=action, modality="request", **slots)


# Both possible object positions are grammatical for a separable particle.
_DEVICE = r"(?:the )?(heat|volume|radio|tv|fan|light|air conditioner)"
_PREFIX = r"(?:(?:can|could|would|will) you (?:please |kindly )?|please |kindly )?"
_SUFFIX = r"(?:,? please)?"
_CLOCK = r"(?:[1-9]|1[0-2])(?::[0-5][0-9])?(?: (?:am|pm))?"
_PLURAL_NUMBER = r"(?:[2-9]|[1-9][0-9]|two|three|four|five|six|seven|eight|nine|ten)"


def _actions(body, accept):
    m = re.fullmatch(_PREFIX + r"(.+?)" + _SUFFIX, body)
    if not m:
        return
    verb = m[1]
    if re.fullmatch(r"(?:call|phone|telephone)(?: my| him| her| them| sister| father| husband)?"
                    r"|my (?:sister|father|husband) call", verb):
        raise Ambiguous("call")
    if re.fullmatch(r"(?:close|open|shut|bring me|get me)(?: it| that)?", verb):
        raise Ambiguous("object")
    if re.fullmatch(r"window|door|(?:open (?:or )?close|close (?:or )?open) (?:the )?(?:window|door)", verb):
        raise Ambiguous("action")
    if re.fullmatch(r"(?:turn|switch) " + _DEVICE + r"(?: on off| off on| up down| down up)?", verb):
        raise Ambiguous("direction")
    # Calling a relative is licensed by their specific relationship, never
    # by their presence in unrelated wellbeing or location questions.
    m = re.fullmatch(r"(?:call|phone|telephone) my (sister|father|husband)", verb)
    if m:
        return accept(request("call", owner="my", relation=m[1]), "call " + m[1])
    if body == "window open please":
        verb = "open window"
    m = re.fullmatch(r"(open|shut|close) (?:the )?(window|door)", verb)
    if m:
        action = "close" if m[1] == "shut" else m[1]
        return accept(request(action, obj=m[2]), action + " " + m[2])
    m = re.fullmatch(r"(?:raise|increase) (?:the )?(volume|heat)|lower (?:the )?(radio)", verb)
    if m:
        verb = "turn up " + m[1] if m[1] else "turn down radio"
    for order in (r"(on|off|up|down) " + _DEVICE, _DEVICE + r" (on|off|up|down)"):
        m = re.fullmatch(r"(turn|switch) " + order, verb)
        if m:
            direction, obj = (m[2], m[3]) if m[2] in {"on", "off", "up", "down"} else (m[3], m[2])
            if m[1] == "switch" and direction in ("up", "down"):
                return
            obj = "TV" if obj == "tv" else obj
            return accept(request("turn", obj=obj, modifier=direction), direction + " " + obj)
    m = re.fullmatch(r"(?:make|prepare) (?:some )?tea for me|(?:make|prepare) me (?:some )?tea", verb)
    if m:
        return accept(request("make", beneficiary="speaker", obj="tea"), "make tea")
    # Both dative orders bind the speaker as beneficiary. Other owners stay unsupported.
    for_me = re.fullmatch(r"(get|bring) (.+) for me", verb)
    if for_me:
        verb = f"{for_me[1]} me {for_me[2]}"
    m = re.fullmatch(r"(get|bring) me (a|another|some) (blanket|hairbrush|juice)", verb)
    if m and (m[1], m[2], m[3]) in {
        ("get", "a", "blanket"), ("bring", "another", "blanket"),
        ("bring", "a", "hairbrush"), ("get", "some", "juice")
    }:
        return accept(request(m[1], beneficiary="speaker", obj=m[3], quantity=m[2],
                              additional=m[2] == "another"), m[1] + " " + m[3])
    if verb in ("look after the kids", "take care of the children", "take care of the kids"):
        return accept(request("care", obj="children"), "care kids")
    if verb == "watch our children":
        return accept(request("watch", obj="children", owner="our"), "watch our children")
    if verb == "sit down":
        return accept(request("sit", modifier="down"), "sit")
    if verb == "help me get up":
        verb = "help me with getting up"
    m = re.fullmatch(r"(?:help|assist) me(?: (?:with )?(shopping|getting up))?", verb)
    if m:
        return accept(request("help", beneficiary="speaker", obj=m[1] or ""), m[1] or "help")


def _receipt(body, accept):
    if re.fullmatch(r"not (?:hot|warm|cold) (?:water|coffee)", body):
        raise Ambiguous("negative")
    explicit = re.fullmatch(r"(?:can|could|may) i (?:have|get) (.+?)" + _SUFFIX, body)
    for_me = re.fullmatch(r"(.+) for me" + _SUFFIX, body)
    noun = (explicit or for_me)[1] if explicit or for_me else body
    if explicit or for_me:
        if noun == "a snack":
            return accept(Frame("receive", beneficiary="speaker", obj="snack", quantity="a",
                                modality="request"), "snack")
        unmeasured = re.fullmatch(r"(some )?(?:(cold|warm|hot) )?(coffee|water)", noun)
        if unmeasured:
            amount, temp, item = unmeasured.groups()
            return accept(Frame("receive", beneficiary="speaker", obj=item,
                                quantity=(amount or "").strip(), temperature=temp or "",
                                modality="request"), "coffee for me" if item == "coffee" else item, temp)
    # A vessel measures the drink. Never move a modifier off the vessel.
    m = re.fullmatch(r"(?:(a|one|1|another|" + _PLURAL_NUMBER + r")( more)? )?"
                     r"(cup|glass)(s|es)? of (?:(hot|cold|warm) )?(water|coffee)", noun)
    if m:
        qty, extra, unit, ending, temp, item = m.groups()
        plural = bool(qty and re.fullmatch(_PLURAL_NUMBER, qty))
        if (ending or "") != (("s" if unit == "cup" else "es") if plural else ""):
            return
        if extra and (not qty or qty in ("another", "a")):
            return
        if not qty and not for_me:
            return
        qty = qty or "a"
    elif not (explicit or for_me):
        words = noun.split()
        tokens = set(words)
        drinks, units, temps = tokens & {"water", "coffee"}, tokens & {"cup", "glass"}, tokens & {"hot", "cold", "warm"}
        if not words or tokens != drinks | units | temps:
            return
        if len(temps) > 1:
            raise Ambiguous("temperature")
        if len(words) != len(tokens) or len(drinks) != 1 or len(units) != 1:
            raise Ambiguous("vessel")
        item, unit, temp = next(iter(drinks)), next(iter(units)), next(iter(temps), "")
        qty, extra = "a", False
    else:
        return
    if unit == "glass" and (item != "water" or temp == "hot"):
        return
    return accept(Frame("receive", beneficiary="speaker", obj=item, quantity=qty, unit=unit,
                        temperature=temp or "", additional=bool(extra or qty == "another"),
                        modality="request"), item, unit, temp)


def _questions(body, accept):
    if body in ("how is your", "how are your", "where is it", "where is my", "where is she"):
        raise Ambiguous("person" if body != "where is it" else "object")
    m = re.fullmatch(r"(?:how is|how's) your (father|mother)(?: doing)?|how are your (children|kids)(?: doing)?", body)
    if m:
        person = m[1] or "children"
        return accept(Frame("question", question="wellbeing", actor="relative", owner="your",
                            relation=person), "how " + person)
    if body in ("how are you", "how are you doing"):
        return accept(Frame("question", question="wellbeing", actor="listener"), "how you")
    m = re.fullmatch(r"(?:where is|where's) (my sister|your bathroom)(?: located)?", body)
    if m:
        owner, target = m[1].split()
        return accept(Frame("question", question="where", actor="target", owner=owner,
                            relation="sister" if owner == "my" else "",
                            obj="bathroom" if owner == "your" else ""), "where " + target)
    m = re.fullmatch(r"why (?:are you|do you feel) (happy|sad)", body)
    if m:
        return accept(Frame("question", question="why", actor="listener", obj=m[1]), m[1])
    # A broad question can be answered with a day or date, not just a clock reading.
    timing = "when" if body.startswith("when ") else "clock"
    if body == "when is the test scheduled":
        body = "when is the test"
    elif body == "when is my appointment with the doctor":
        body = "when is my doctor's appointment"
    m = re.fullmatch(r"(?:at what time is|when is|what time(?: is)?) "
                     r"(?:(my|the) )?(doctor(?:'s)? appointment|test|tomorrow's party|party tomorrow)", body)
    if m:
        if m[2].startswith("doctor"):
            if m[1] != "my":
                raise Ambiguous("owner")
            return accept(Frame("question", question=timing, actor="event", owner="my",
                                obj="doctor's appointment"), "appointment")
        if m[2] == "test" and m[1] == "the":
            return accept(Frame("question", question=timing, actor="event", obj="test"), "test")
        if (m[1], m[2]) in ((None, "tomorrow's party"), ("the", "party tomorrow")):
            return accept(Frame("question", question=timing, actor="event", obj="party",
                                time="tomorrow"), "party tomorrow")
    if re.fullmatch(r"(?:when|what time) does the bus (?:leave|depart)", body):
        return accept(Frame("question", question=timing, actor="bus", action="depart"), "bus")
    if re.fullmatch(r"(?:when|what time) will you (?:return|be back)", body):
        return accept(Frame("question", question=timing, actor="listener", action="return",
                            tense="future"), "return")
    if body in ("what time works for you", "what time is good for you"):
        return accept(Frame("question", question="availability", actor="listener"), "convenient")
    if body in ("what for lunch", "what's for lunch", "what is for lunch"):
        return accept(Frame("question", question="menu", obj="lunch", actor="meal"), "lunch menu")
    if body in ("lunch almost ready", "is lunch almost ready", "is lunch nearly ready"):
        return accept(Frame("question", question="ready", obj="lunch", actor="meal",
                            modifier="almost"), "lunch ready")


def _schedule(body, accept):
    if body in ("let's meet at", "let us meet at", "shall we meet at", "can we meet at"):
        raise Ambiguous("meeting")
    m = re.fullmatch(r"(let's|let us|can we|shall we) meet(?: up)?"
                     r"( at the park)?( today| in half an hour| at " + _CLOCK + r")?", body)
    if m and (m[2] or m[3]):
        place, when = (m[2] or "").strip(), (m[3] or "").strip()
        # Keep feasibility questions distinct from proposals and invitations.
        mode = {"can we": "can", "shall we": "shall"}.get(m[1], "let")
        relative = when == "in half an hour"
        return accept(Frame("meeting", actor="both", action="meet", modality=mode,
                            location=place, duration=when if relative else "",
                            time="" if relative else when, tense="future",
                            question="" if mode == "let" else "yes/no"),
                      "meet park" if place or when.startswith("at ") else "meet today",
                      "half an hour" if relative else "meet today" if when == "today" else "")
    m = re.fullmatch(r"(?:i have a |i've got a )?doctor(?:'s)? appointment( next tuesday morning)?", body)
    if m and (m[1] or body.startswith("i")):
        return accept(Frame("appointment", action="have", obj="doctor's appointment",
                            time="next Tuesday morning" if m[1] else ""),
                      "next Tuesday morning" if m[1] else "have appointment")


def _personal(body, accept):
    if body in ("i feel hot and cold", "i feel cold and hot"):
        raise Ambiguous("state")
    m = re.fullmatch(r"(i feel |i am |i'm |i do not feel |i don't feel )?(not )?"
                     r"(very |too )?(cold|tired|warm|hot|happy|sad)( yet)?", body)
    if m:
        prefix, neg, degree, state, yet = m.groups()
        if not prefix and (state != "tired" or (neg and not yet)):
            return
        if prefix in ("i don't feel ", "i do not feel "):
            if neg:
                return
            neg = True
        if (neg and degree) or (yet and not neg) or (degree == "too " and state in ("happy", "sad")):
            return
        # Gradable states take explicit degrees. "Too" never becomes "very".
        return accept(Frame("state", obj=state, negative=bool(neg), scope="state" if neg else "",
                            intensity=(degree or "").strip(), time="yet" if yet else ""),
                      state, (degree or "").strip(), "not yet" if yet else "")
    m = re.fullmatch(r"(?:it is |it's )?(very |too )?hot here", body)
    if m:
        degree = (m[1] or "").strip()
        return accept(Frame("ambient", actor="environment", obj="hot", location="here",
                            intensity=degree), "here", degree)
    if body.startswith("i'd like "):
        body = "i would like " + body[len("i'd like "):]
    m = re.fullmatch(r"(?:i )?(need|want|would like) (?:help|assistance)"
                     r"(?: (?:with )?(getting up|shopping))?" + _SUFFIX, body)
    if m:
        mode = m[1]
        return accept(Frame("assistance", modality=mode, action="help", obj=m[2] or "",
                            modifier="please" if body.endswith(" please") else "",
                            beneficiary="speaker"), m[2] or "help", "shopping" if mode != "need" else "")
    if re.fullmatch(r"(?:i )?(?:want|would like) to (?:eat lunch now|meet with you)", body):
        eat = body.endswith("now")
        return accept(Frame("desire", action="eat" if eat else "meet", obj="lunch" if eat else "you",
                            modality="would like" if "would like" in body else "want", time="now" if eat else ""), "eat lunch" if eat else "meet with you")
    if re.fullmatch(r"(?:i )?(?:don't|do not) want to be left (?:alone|by myself)", body):
        return accept(Frame("alone", negative=True, scope="want", modality="want",
                            action="be left", modifier="alone"), "alone")
    if body in ("i'm happy for you", "i am happy for you"):
        return accept(Frame("happy", obj="happy", beneficiary="listener"), "happy for you")
    if body in ("i need sleep now", "i need to sleep now"):
        return accept(Frame("sleep", action="sleep", modality="need", time="now"), "sleep now")
    if body == "i just need another pillow":
        return accept(Frame("need", obj="pillow", additional=True, quantity="one",
                            modifier="only", modality="need"), "extra pillow")
    if re.fullmatch(r"(?:i )?(?:can't|cannot) hear the (?:tv|television)", body):
        return accept(Frame("hear", modality="ability", action="hear", obj="TV",
                            negative=True, scope="ability"), "hear TV")
    if re.fullmatch(r"(?:the )?lights (?:are )?not working", body):
        return accept(Frame("fault", actor="lights", negative=True, scope="working",
                            tense="present progressive"), "fault")


def _social(body, accept):
    m = re.fullmatch(r"(?:many thanks|thanks|thank you)(?: for (the water|your help|helping me|"
                     r"(?:the )?fruit basket|everything|your kindness|being kind|(?:your )?get[ -]well wishes))?", body)
    if m:
        reason = {"get well wishes": "your get-well wishes", "your get well wishes": "your get-well wishes",
                  "helping me": "your help", "fruit basket": "the fruit basket",
                  "being kind": "your kindness", "get-well wishes": "your get-well wishes"}.get(m[1], m[1] or "")
        return accept(Frame("gratitude", obj=reason.removeprefix("your "),
                            owner="your" if reason.startswith("your ") else ""), ("thanks " + reason).strip())
    if body in ("no help now thanks", "no, i don't need help now, thanks",
                "i don't need help now thanks", "no help now, thanks"):
        return accept(Frame("refuse", obj="help", negative=True, scope="need", time="now"), "refuse")
    if body in ("no thanks", "no, thanks", "no thank you", "no, thank you"):
        return accept(Frame("decline", negative=True, scope="offer"), "decline")
    if body == "no visitors":
        return accept(Frame("exclude", actor="visitors", negative=True, scope="come"), "exclude")
    if body in ("hello", "hi", "hello there", "hi there", "good morning"):
        morning = body == "good morning"
        return accept(Frame("greet", time="morning" if morning else ""), "morning" if morning else "hello")
    if re.fullmatch(r"would you like (?:some )?ice cream", body):
        return accept(Frame("offer", obj="ice cream", beneficiary="listener",
                            modality="offer", question="yes/no"), "offer ice cream")


def interpret(text, evidence):
    if len(text) > 512:
        return
    text = unicodedata.normalize("NFC", " ".join(text.split())).replace("\u2019", "'").lower()
    body = text[:-1].rstrip() if text.endswith((".", "!", "?")) else text
    candidates = set()

    def accept(frame, *required):
        keys = tuple(key for key in required if key)
        if keys and all(key in evidence for key in keys):
            candidates.add(Meaning(frame, tuple(text.split()), tuple(evidence[k] for k in keys)))

    for rule in (_questions, _schedule, _personal, _social, _actions, _receipt):
        rule(body, accept)
    if len(candidates) > 1:
        raise Ambiguous("question")
    if candidates:
        meaning = candidates.pop()
        # Unmarked "will you" may ask about intent. Retain an explicit
        # request marker or the exact request attested by the supporting row.
        if (meaning.purpose == "action" and body.startswith("will you ")
                and not body.startswith(("will you please ", "will you kindly "))
                and not body.endswith(" please")
                and not any(body == row.original_sentence.lower().removesuffix("?")
                            for row in meaning.evidence)):
            raise Ambiguous("intent")
        if text.endswith("?") and not meaning.frame.question and not (
            meaning.purpose in ("action", "receive") and
            body.startswith(("can you ", "could you ", "will you ", "would you ",
                             "may i ", "can i ", "could i "))
        ):
            raise Ambiguous("question")
        return meaning
