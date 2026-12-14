"""Structural checks for the reference CSV, loader and evaluation fixtures."""

from collections import Counter
import csv
from pathlib import Path

import pytest

from src.dataset_loader import (
    CATEGORIES, DATASET_HEADER, DatasetEntry, DatasetValidationError,
    dataset_text_key, load_dataset,
)


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests" / "fixtures"

# Artificial loader fixtures. The curated project CSV uses verified source text.
FIRST = ("NV-REF-0001", "sent_train_aac.txt:1", "food_drink",
         "not 2 cups, just 1", "I don't want 2 cups, just 1.", "Ask for one cup instead of two.")
SECOND = ("NV-REF-0002", "sent_train_aac.txt:2", "social",
          "say hello", "Hello!", "Greet someone.")


def write_csv(path, rows, header=DATASET_HEADER):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(header)
        writer.writerows(rows)
    return path


def test_committed_reference_data():
    entries = load_dataset(ROOT / "dataset.csv")
    assert len(entries) == 106
    assert [entry.entry_id for entry in entries] == sorted(entry.entry_id for entry in entries)
    assert {entry.category for entry in entries} == CATEGORIES


def test_preserves_quoted_punctuation_negation_and_numbers(tmp_path):
    path = write_csv(tmp_path / "dataset.csv", [FIRST, SECOND])
    assert load_dataset(path) == [DatasetEntry(*FIRST), DatasetEntry(*SECOND)]


def test_missing_csv(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "missing.csv")


def test_invalid_header(tmp_path):
    path = write_csv(tmp_path / "dataset.csv", [], header=("fragment", "meaning"))
    with pytest.raises(DatasetValidationError, match="invalid header"):
        load_dataset(path)


def test_empty_dataset(tmp_path):
    path = write_csv(tmp_path / "dataset.csv", [])
    with pytest.raises(DatasetValidationError, match="contains no records"):
        load_dataset(path)


@pytest.mark.parametrize(("rows", "message"), [
    ([FIRST[:-1]], "expected 6 fields"),
    ([(*FIRST[:-1], "  ")], "intended_meaning is blank"),
    ([FIRST, FIRST], "duplicate entry_id"),
    ([FIRST, (*SECOND[:3], "NOT 2 CUPS, JUST 1!", *SECOND[4:])], "duplicate normalized fragment"),
    ([FIRST, (*SECOND[:4], FIRST[4].upper(), SECOND[5])], "duplicate normalized original sentence"),
    ([(FIRST[0], "sent_test_aac.txt:1", *FIRST[2:])], "invalid source_id"),
    ([(FIRST[0], "sent_train_aac.txt:2", *FIRST[2:])], "does not match valid train provenance"),
    ([("NV-REF-5020", "sent_train_aac.txt:5020", *FIRST[2:])], "does not match valid train provenance"),
    ([(FIRST[0], FIRST[1], "other", *FIRST[3:])], "unknown category"),
])
def test_invalid_rows(tmp_path, rows, message):
    path = write_csv(tmp_path / "dataset.csv", rows)
    with pytest.raises(DatasetValidationError, match=message):
        load_dataset(path)


def test_invalid_utf8(tmp_path):
    path = tmp_path / "dataset.csv"
    path.write_bytes(b"\xff")
    with pytest.raises(DatasetValidationError, match="UTF-8"):
        load_dataset(path)


def test_malformed_quoted_csv(tmp_path):
    path = write_csv(tmp_path / "dataset.csv", [])
    with path.open("a", encoding="utf-8") as file:
        file.write('"unterminated')
    with pytest.raises(DatasetValidationError, match="malformed CSV"):
        load_dataset(path)


def test_evaluation_provenance_and_counts():
    with (FIXTURES / "evaluation_cases.csv").open(encoding="utf-8", newline="") as file:
        cases = list(csv.DictReader(file, strict=True))
    assert len(cases) == len({case["case_id"] for case in cases}) == 36
    assert Counter(case["provenance"] for case in cases) == {"imagine_test": 30, "project_authored": 6}
    assert {case["expected_result"] for case in cases} == {
        "supported", "preserve_or_reject", "ambiguous", "unsupported", "invalid_input"
    }
    for case in cases:
        if case["provenance"] == "imagine_test":
            assert case["source_id"].startswith("sent_test_aac.txt:")
            assert case["original_sentence"]
        else:
            assert case["source_id"].startswith("project:safety:")
            assert case["original_sentence"] == ""
    blank_inputs = {case["input_fragment"] for case in cases if case["expected_result"] == "invalid_input"}
    assert blank_inputs == {"", " \t "}


def test_no_exact_normalized_overlap_with_evaluation():
    reference = load_dataset(ROOT / "dataset.csv")
    reference_keys = {dataset_text_key(text) for entry in reference
                      for text in (entry.fragment, entry.original_sentence)}
    with (FIXTURES / "evaluation_cases.csv").open(encoding="utf-8", newline="") as file:
        cases = list(csv.DictReader(file, strict=True))
    evaluated = [dataset_text_key(case["input_fragment"]) for case in cases
                 if case["input_fragment"].strip()]
    originals = [dataset_text_key(case["original_sentence"]) for case in cases if case["original_sentence"]]
    assert len(evaluated) == len(set(evaluated))
    assert len(originals) == len(set(originals))
    assert reference_keys.isdisjoint(evaluated)
    assert reference_keys.isdisjoint(originals)
