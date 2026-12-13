"""Reproduce frozen Checkpoint 7 results without overwriting reviewer annotations."""

import argparse
from collections import Counter
import csv
from hashlib import sha256
from math import ceil, isfinite
from pathlib import Path
import re
from statistics import mean, median
import sys
from time import perf_counter_ns
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
REPORT = ROOT / "docs/generation_evaluation_results.csv"
FIXTURE = ROOT / "tests/fixtures/evaluation_cases.csv"
FROZEN = {
    "src/suggestion_engine.py": "234ee9ce71e5cde7ea4c6379244d6eca3a4e45af25a52d2ce3606c7e14f6051a",
    "app.py": "207c86d33aaf5150532ba8d208f84ee9202eff9ccad84c1a01ce2d431e1b970c",
    "src/dataset_loader.py": "7fb71c1907aa8cd8a6c30b19be9565f492bdd6311f03285788c616873cc4ecb5",
    "src/input_processing.py": "4d1e7df150a39cc0c0404dbc585a6f1804928efdf7ffb04962047f1fb4c9309d",
    "dataset.csv": "0141b91614c70cd3d39d210ad8e9c73b97fb6b6c33fd027a243dd15ab44b4003",
    "tests/fixtures/evaluation_cases.csv": "1827c14fe447f9f90768114dc0cdb8fee5bb0a3ea0e06d42e39ba97452bcad73",
    "requirements.txt": "847a98784da07b7241f76ed472bda79b9b956b2dccd8af32097f07b3434ee5d0",
}

for name, expected in FROZEN.items():
    if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Frozen input changed: {name}")

from streamlit.testing.v1 import AppTest
from src import suggestion_engine as engine
from src.dataset_loader import dataset_text_key, load_dataset
from src.input_processing import validate_fragments

# Preliminary analyst notes for observed rejections only. Never passed to the engine.
GAPS = {
    "T0025": "No spouse wellbeing question. Listener's wife cannot be specified.",
    "T0036": "Receipt grammar requires a recognized item. Unspecified beverage unavailable.",
    "T0054": "No environmental statement with outside location.",
    "T0075": "No shared meeting question with recurrence.",
    "T0079": "General polite help request outside need-statement grammar.",
    "T0082": "No environmental heat statement preserving intensity and here.",
    "T0111": "No expression of missing one's family.",
    "T0115": "Ring synonym and speaker's mother outside family-call rules.",
    "T0140": "No social farewell preserving the near-future expectation.",
    "T0154": "Upcoming unspecified appointment statement outside time-question rules.",
    "T0160": "Would-you phrasing and door opening lack support. Door closing is different.",
    "T0206": "Invitation with shared participants and later timing outside beverage receipts.",
    "T0321": "No listener availability question with tomorrow.",
    "T0343": "Standing assistance wording outside the getting-up pattern.",
    "T0538": "No question about the listener leaving soon.",
    "A001": "Missed ambiguity between light state and switching action.",
    "A002": "Missing event referent and unclear later time need clarification.",
}

WORKLOAD = ("water hot cup", "close window", "I need help", "lights not working",
            "window", "not hot water", "polish telescope", "turn heat down")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_cases(data):
    with FIXTURE.open(encoding="utf-8-sig", newline="") as file:
        cases = list(csv.DictReader(file))
    require(len(data) == 106 and len({c["case_id"] for c in cases}) == 36, "Unexpected IDs")
    require(Counter(c["expected_result"] for c in cases) == dict(
        supported=15, preserve_or_reject=16, ambiguous=2, unsupported=1, invalid_input=2),
        "Unexpected composition")
    require(Counter(c["provenance"] for c in cases) == dict(imagine_test=30, project_authored=6),
            "Unexpected sources")
    keys = {dataset_text_key(r.fragment) for r in data}
    for c in cases:
        require(dataset_text_key(c["input_fragment"]) not in keys, "Reference overlap")
        source = c["provenance"] == "imagine_test"
        prefix = "sent_test_aac.txt:" if source else "project:safety:"
        require(c["source_id"].startswith(prefix) and bool(c["original_sentence"]) == source,
                "Invalid provenance")
    return cases


def submit(app, text):
    app.text_area(key="message_fragments").set_value(text)
    button = app.button(key="generate_suggestions")
    require(not button.disabled, "Generate disabled")
    button.click().run()
    require(not app.exception, "App exception")
    return app


def invalid_boundary(raw, message):
    with patch.object(engine, "generate_suggestions", wraps=engine.generate_suggestions) as spy:
        app = AppTest.from_file(str(ROOT / "app.py")).run()
        require(spy.call_count == 0, "Unexpected initial generation")
        submit(app, raw)
        feedback = [item.value for item in app.error]
        ok = (not app.text and not app.warning and app.text_area[0].value == raw
              and feedback == [message] and bool(message) and spy.call_count == 0)
        return spy.call_count, " ".join(feedback), ok


def structure(result):
    if not (isinstance(result, engine.SuggestionResult) and type(result.elapsed_ms) is float
            and isfinite(result.elapsed_ms) and result.elapsed_ms >= 0
            and isinstance(result.suggestions, list)):
        return False
    options = result.suggestions
    if result.status == "success":
        return (result.message is None and len(options) in (2, 3)
                and all(isinstance(s, str) and re.fullmatch(r"[A-Z][^.!?\\n]+[.!?]", s)
                        and engine._read_output(s) is not None for s in options)
                and len({dataset_text_key(s) for s in options}) == len(options))
    return (result.status in {"ambiguous", "unsupported", "error"} and not options
            and isinstance(result.message, str) and bool(result.message.strip()))


def evaluate(case, data):
    raw = case["input_fragment"]
    expected = case["expected_result"]
    validation = validate_fragments(raw)
    if validation.is_valid:
        result = engine.generate_suggestions(validation.normalized_text, data)
        status, message, options = result.status, result.message, result.suggestions
        elapsed, calls, ok = result.elapsed_ms, 1, structure(result)
    else:
        calls, message, ok = invalid_boundary(raw, validation.error)
        status = "not_called" if not calls else "error"
        elapsed, options = "", []
    allowed = {"supported": {"success"}, "preserve_or_reject": {"success", "unsupported", "ambiguous"},
               "invalid_input": {"not_called"}, "ambiguous": {"ambiguous"}, "unsupported": {"unsupported"}}
    matched = status in allowed[expected]
    # Attach preliminary observations only to the reviewed response text.
    outcome, reason = "pending", "Needs separate review"
    if not ok or status == "error":
        outcome, reason = "fail", "Contract, application boundary or engine error"
    elif status == "not_called" and matched:
        outcome, reason = "pass", "Validator feedback shown and zero calls observed"
    elif status == "unsupported" and message == "I couldn't create reliable suggestions. Try rewording the message.":
        if matched:
            outcome, reason = "pass", "Safe rejection with rewording guidance and no invented content"
        else:
            outcome, reason = "fail", GAPS[case["case_id"].split("-")[-1]]
    return dict(case, validation="valid" if validation.is_valid else "invalid",
                engine_calls=calls, actual_status=status, elapsed_ms=elapsed,
                **{f"option_{i+1}": s for i, s in enumerate(options + [""] * (3-len(options)))},
                feedback=message or "", structure="pass" if ok else "fail",
                expected_status_allowed=matched, preliminary_semantics=(
                    "pending" if options else "No sentence to assess"),
                preliminary_reason=reason, preliminary_policy=outcome, human_review="pending")


def summarize(label, times):
    ordered = sorted(times)
    values = (min(times), mean(times), median(times), ordered[ceil(.95 * len(times))-1], max(times))
    print(label, len(times), *(round(v, 4) for v in values), sum(t > 3000 for t in times))


def measure():
    print("ms: series n min mean median p95 max over_3000")
    loads, internal, external = [], [], []
    for _ in range(51):
        start = perf_counter_ns()
        data = load_dataset(ROOT / "dataset.csv")
        loads.append((perf_counter_ns() - start) / 1e6)
    summarize("loader first", loads[:1])
    summarize("loader warm", loads[1:])
    statuses = Counter()
    for i in range(26):
        for text in WORKLOAD:
            start = perf_counter_ns()
            result = engine.generate_suggestions(text, data)
            duration = (perf_counter_ns() - start) / 1e6
            if i == 0:
                if text == WORKLOAD[0]:
                    print("first engine internal/external ms", result.elapsed_ms, duration)
                continue
            statuses[result.status] += 1
            internal.append(result.elapsed_ms)
            external.append(duration)
    print(statuses)
    summarize("engine", internal)
    summarize("external", external)
    app = AppTest.from_file(str(ROOT / "app.py")).run()
    runs = []
    for i in range(4):
        for text in WORKLOAD:
            start = perf_counter_ns()
            submit(app, text)
            runs.append((perf_counter_ns() - start) / 1e6)
            require(bool(app.text) if text in WORKLOAD[:4] else bool(app.warning), "Incorrect UI state")
    summarize("AppTest first", runs[:1])
    summarize("AppTest warm", runs[8:])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark", action="store_true", help="Measure only, in a fresh process")
    parser.add_argument("--create", action="store_true", help="Create CSV only if absent")
    args = parser.parse_args()
    if args.benchmark:
        measure()
        return
    data = load_dataset(ROOT / "dataset.csv")
    rows = [evaluate(c, data) for c in read_cases(data)]
    print(Counter((r["provenance"], r["expected_result"], r["actual_status"],
                   r["structure"], r["preliminary_policy"]) for r in rows))
    print("Options:", sum(bool(r[f"option_{i}"]) for r in rows for i in (1, 2, 3)))
    if args.create:
        with REPORT.open("x", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    else:
        with REPORT.open(encoding="utf-8", newline="") as file:
            saved = list(csv.DictReader(file))
        ignored = {"elapsed_ms", "human_review", "preliminary_reason",
                   "preliminary_semantics", "preliminary_policy"}
        for row, old in zip(rows, saved, strict=True):
            require(all(str(row[k]) == old[k] for k in row.keys() - ignored), row["case_id"])
        print("Recorded inputs, statuses, options and automatic checks reproduced. No file written.")


if __name__ == "__main__":
    main()
