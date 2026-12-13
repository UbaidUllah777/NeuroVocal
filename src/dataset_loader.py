"""Load NeuroVocal's curated Imagine AAC reference data."""

import csv
from dataclasses import dataclass, fields
from pathlib import Path
import re
import unicodedata


@dataclass(frozen=True)
class DatasetEntry:
    entry_id: str
    source_id: str
    category: str
    fragment: str
    original_sentence: str
    intended_meaning: str


class DatasetValidationError(ValueError):
    """The reference CSV was readable but did not satisfy its data contract."""


DATASET_HEADER = tuple(field.name for field in fields(DatasetEntry))
CATEGORIES = frozenset({
    "food_drink", "comfort", "household", "personal_assistance",
    "family_communication", "scheduling", "social",
})
_SOURCE_ID = re.compile(r"sent_train_aac\.txt:([1-9][0-9]*)")
_TRAIN_LINE_COUNT = 5019
_WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)*")


def dataset_text_key(text: str) -> str:
    """Normalize text for duplicate checks while preserving stored text."""
    normalized = unicodedata.normalize("NFKC", text).replace("’", "'").casefold()
    return " ".join(_WORD.findall(normalized))


def load_dataset(path: Path) -> list[DatasetEntry]:
    """Return entries in CSV order from an explicit path.

    FileNotFoundError and other OSErrors propagate. Invalid UTF-8, CSV syntax
    or record data raise DatasetValidationError with source location.
    """
    entries: list[DatasetEntry] = []
    ids: set[str] = set()
    fragments: set[str] = set()
    sentences: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle, strict=True)
        try:
            if tuple(next(reader, [])) != DATASET_HEADER:
                raise DatasetValidationError(
                    f"{path}: invalid header. Expected {', '.join(DATASET_HEADER)}."
                )
            for values in reader:
                location = f"{path}:{reader.line_num}"
                if len(values) != len(DATASET_HEADER):
                    raise DatasetValidationError(f"{location}: expected {len(DATASET_HEADER)} fields.")
                for field, value in zip(DATASET_HEADER, values, strict=True):
                    if not value.strip():
                        raise DatasetValidationError(f"{location}: {field} is blank.")
                    if value.splitlines() != [value]:
                        raise DatasetValidationError(f"{location}: {field} must occupy one line.")

                entry = DatasetEntry(*values)
                source = _SOURCE_ID.fullmatch(entry.source_id)
                if not source or len(source[1]) > len(str(_TRAIN_LINE_COUNT)):
                    raise DatasetValidationError(f"{location}: invalid source_id {entry.source_id!r}.")
                source_line = int(source[1])
                if source_line > _TRAIN_LINE_COUNT or entry.entry_id != f"NV-REF-{source_line:04d}":
                    raise DatasetValidationError(f"{location}: entry_id does not match valid train provenance.")
                if entry.category not in CATEGORIES:
                    raise DatasetValidationError(f"{location}: unknown category {entry.category!r}.")
                if entry.entry_id in ids:
                    raise DatasetValidationError(f"{location}: duplicate entry_id {entry.entry_id!r}.")

                fragment = dataset_text_key(entry.fragment)
                sentence = dataset_text_key(entry.original_sentence)
                if not fragment or not sentence:
                    raise DatasetValidationError(f"{location}: fragment and original_sentence need text.")
                if fragment in fragments:
                    raise DatasetValidationError(f"{location}: duplicate normalized fragment.")
                if sentence in sentences:
                    raise DatasetValidationError(f"{location}: duplicate normalized original sentence.")
                ids.add(entry.entry_id)
                fragments.add(fragment)
                sentences.add(sentence)
                entries.append(entry)
        except UnicodeDecodeError as error:
            raise DatasetValidationError(f"{path}: expected a UTF-8 CSV.") from error
        except csv.Error as error:
            raise DatasetValidationError(f"{path}:{reader.line_num}: malformed CSV ({error}).") from error
    if not entries:
        raise DatasetValidationError(f"{path}: dataset contains no records.")
    return entries
