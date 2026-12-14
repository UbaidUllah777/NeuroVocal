"""Bounded, deterministic sentence suggestions from supplied NeuroVocal references."""

from collections.abc import Sequence
from dataclasses import dataclass
import re
import time
from typing import Literal

from src.dataset_loader import DatasetEntry
from src.reference_evidence import _collect_evidence, _facts
from src.semantic_parser import Ambiguous as _Ambiguous, GUIDANCE as _GUIDANCE, interpret as _interpret
from src.sentence_realizer import compose as _compose, read_output as _read_output


@dataclass
class SuggestionResult:
    status: Literal["success", "unsupported", "ambiguous", "error"]
    suggestions: list[str]
    message: str | None
    elapsed_ms: float


def _verified_options(meaning):
    options = []
    seen = set()
    for sentence in _compose(meaning):
        if _read_output(sentence) != meaning.frame:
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
