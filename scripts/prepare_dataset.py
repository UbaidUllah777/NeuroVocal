"""Rebuild the curated CSVs from the checksum-verified Imagine AAC files."""

import argparse
import csv
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path

from src.dataset_loader import CATEGORIES, DATASET_HEADER, dataset_text_key, load_dataset


SOURCE_HASHES = {
    "readme.txt": "556d1e4e136cf2f6b16296880df86301c260b669ea2eb4566ca164cdadc0f850",
    "sent_train_aac.txt": "ddc0ad61652cec5f4a8b76f1dd63f92fa9d5c1197e0a65f7a13d71873aed91bd",
    "sent_dev_aac.txt": "ea15844416675800787f13767b3ab94d982a656094ee1865692af7947e8ad524",
    "sent_test_aac.txt": "e42988d0a8345bc05499ea49cd79a0bb2518f9670cf6431e51ad58e08114091b",
}
CURATION_HEADER = (
    "split", "line", "category", "fragment", "intent", "expected_result",
    "critical_details", "acceptance_tests",
)
EVALUATION_HEADER = (
    "case_id", "provenance", "source_id", "category", "input_fragment",
    "original_sentence", "expected_intent", "expected_result", "critical_details",
    "acceptance_tests",
)
EVALUATION_RESULTS = {"supported", "preserve_or_reject", "ambiguous", "unsupported", "invalid_input"}


def verify_sources(source_dir: Path) -> dict[str, list[str]]:
    sources = {}
    for filename, expected in SOURCE_HASHES.items():
        content = (source_dir / filename).read_bytes()
        if sha256(content).hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch for {filename}.")
        sources[filename] = content.decode("ascii").splitlines()
    return sources


def read_curation(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file, delimiter="\t", strict=True)
        if tuple(reader.fieldnames or ()) != CURATION_HEADER:
            raise ValueError(f"Unexpected curation columns in {path}.")
        rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"Unexpected curation field count in {path}.")
    return rows


def make_records(annotations, sources):
    earlier_sentences = {
        dataset_text_key(sentence)
        for filename in ("sent_train_aac.txt", "sent_dev_aac.txt")
        for sentence in sources[filename]
    }
    reference, evaluation = [], []
    seen = set()
    for row in annotations:
        split = row["split"]
        line = int(row["line"])
        location = (split, line)
        if split not in ("train", "test", "project") or line < 1 or location in seen:
            raise ValueError(f"Invalid or repeated annotation {location}.")
        seen.add(location)

        category, fragment, intent = row["category"], row["fragment"], row["intent"]
        if split == "project":
            source_id = f"project:safety:{line:03d}"
            sentence = ""
        else:
            filename = f"sent_{split}_aac.txt"
            if line > len(sources[filename]):
                raise ValueError(f"Out-of-range annotation {location}.")
            source_id = f"{filename}:{line}"
            sentence = sources[filename][line - 1]
            if not sentence.strip():
                raise ValueError(f"No source sentence for {source_id}.")

        if split == "train":
            reference.append((f"NV-REF-{line:04d}", source_id, category, fragment, sentence, intent))
            continue

        expected = row["expected_result"]
        allowed_categories = CATEGORIES
        if split == "project":
            allowed_categories = CATEGORIES | {"out_of_scope", "input_validation"}
        has_input = bool(fragment.strip())
        input_required = expected != "invalid_input"
        if (category not in allowed_categories or expected not in EVALUATION_RESULTS
                or any(not row[field].strip() for field in ("intent", "critical_details", "acceptance_tests"))
                or has_input != input_required):
            raise ValueError(f"Invalid evaluation annotation {location}.")
        if split == "test" and dataset_text_key(sentence) in earlier_sentences:
            raise ValueError(f"Held-out sentence duplicates an earlier source split: {source_id}.")

        case_id = f"NV-EVAL-T{line:04d}" if split == "test" else f"NV-EVAL-A{line:03d}"
        provenance = "imagine_test" if split == "test" else "project_authored"
        evaluation.append((case_id, provenance, source_id, category, fragment, sentence, intent,
                           expected, row["critical_details"], row["acceptance_tests"]))

    if not reference or not evaluation:
        raise ValueError("Curation must include both reference entries and evaluation cases.")
    return sorted(reference), sorted(evaluation)


def check_overlap(reference, evaluation) -> list[tuple[str, str, float]]:
    ref_keys = [
        (row[0], {dataset_text_key(row[3]), dataset_text_key(row[4])}) for row in reference
    ]
    eval_keys = [(row[0], {dataset_text_key(row[4]), dataset_text_key(row[5])} - {""})
                 for row in evaluation]
    near = []
    for case_id, case_keys in eval_keys:
        for entry_id, entry_keys in ref_keys:
            if case_keys & entry_keys:
                raise ValueError(f"Exact normalized reference/evaluation overlap: {case_id}, {entry_id}.")
            similarity = max((SequenceMatcher(None, a, b, autojunk=False).ratio()
                              for a in case_keys for b in entry_keys), default=0.0)
            if similarity >= 0.85:
                near.append((case_id, entry_id, similarity))
    return near


def write_csv(path: Path, header, rows) -> None:
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-dir", required=True, type=Path, help="Directory with the four official files.")
    parser.add_argument("--output-dir", required=True, type=Path, help="A new directory for the rebuilt CSVs.")
    args = parser.parse_args()

    sources = verify_sources(args.source_dir)
    annotations = read_curation(Path(__file__).with_name("dataset_curation.tsv"))
    reference, evaluation = make_records(annotations, sources)
    near = check_overlap(reference, evaluation)

    args.output_dir.mkdir()
    fixture_dir = args.output_dir / "tests" / "fixtures"
    fixture_dir.mkdir(parents=True)
    reference_csv = args.output_dir / "dataset.csv"
    write_csv(reference_csv, DATASET_HEADER, reference)
    write_csv(fixture_dir / "evaluation_cases.csv", EVALUATION_HEADER, evaluation)
    load_dataset(reference_csv)
    print(f"Verified source hashes. Wrote {len(reference)} reference entries and {len(evaluation)} evaluation cases.")
    print("Exact normalized reference/evaluation overlap: 0.")
    for case_id, entry_id, similarity in near:
        print(f"Review near match: {case_id} / {entry_id} ({similarity:.3f})")


if __name__ == "__main__":
    main()
