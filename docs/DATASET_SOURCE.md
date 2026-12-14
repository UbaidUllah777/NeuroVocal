# NeuroVocal dataset source

## Source and attribution

NeuroVocal uses **A Crowdsourced Corpus of AAC-like Communications** (Imagine AAC Corpus) by **Keith Vertanen and Per Ola Kristensson**. The publishers recruited Amazon Mechanical Turk workers to write hypothetical communications for a scanning-style augmentative and alternative communication (AAC) interface. The original corpus is human-authored. Its utterances come from imagined situations. This adaptation supports a limited academic prototype. Clinical validation and clinical effectiveness are outside its scope. [Official corpus page](https://aactext.org/imagine/) · [Original README](https://aactext.org/imagine/aac_comm/readme.txt)

Vertanen, K., & Kristensson, P. O. (2011). The imagination of crowds: Conversational AAC language modeling using crowdsourcing and large data sources. *Proceedings of the Conference on Empirical Methods in Natural Language Processing*, 700–711. [ACL Anthology](https://aclanthology.org/D11-1065/)

**Attribution for the two CSVs.** Selected excerpts from Imagine AAC by Keith Vertanen and Per Ola Kristensson, reproduced from the downloads below under **CC BY 4.0**. NeuroVocal selected and categorized records, derived fragments, annotated meaning and added project-authored evaluation probes. The `original_sentence` field retains the published wording. The corpus creators have no role in this adaptation. [Official license statement](https://aactext.org/imagine/) · [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/legalcode.en)

The publisher's CC BY 4.0 notice covers the files used here. It expressly excludes `lm_test_switch.txt` and `lm_test_comm.txt`, which were left out along with the archive, models and unrelated datasets. When redistributing excerpts, retain creator credit, source, license link and the modification notice. [Publisher license scope](https://aactext.org/imagine/) · [Creative Commons attribution requirements](https://creativecommons.org/licenses/by/4.0/)

## Verified files and original splits

Accessed December 12, 2026 (America/Toronto). Each direct download returned HTTP 200 with `text/plain`. The file lengths and hashes are for the original bytes, including line endings.

| Official download | Bytes | Physical lines | SHA-256 |
| --- | ---: | ---: | --- |
| [readme.txt](https://aactext.org/imagine/aac_comm/readme.txt) | 2,309 | 46 | `556d1e4e136cf2f6b16296880df86301c260b669ea2eb4566ca164cdadc0f850` |
| [sent_train_aac.txt](https://aactext.org/imagine/aac_comm/sent_train_aac.txt) | 127,606 | 5,019 | `ddc0ad61652cec5f4a8b76f1dd63f92fa9d5c1197e0a65f7a13d71873aed91bd` |
| [sent_dev_aac.txt](https://aactext.org/imagine/aac_comm/sent_dev_aac.txt) | 14,946 | 557 | `ea15844416675800787f13767b3ab94d982a656094ee1865692af7947e8ad524` |
| [sent_test_aac.txt](https://aactext.org/imagine/aac_comm/sent_test_aac.txt) | 13,795 | 566 | `e42988d0a8345bc05499ea49cd79a0bb2518f9670cf6431e51ad58e08114091b` |

The README describes source splits by worker (80% train, 10% dev, 10% test). The three current downloads contain **6,142 nonblank lines**, one utterance per line, with ASCII text (valid UTF-8) and CRLF line endings. The paper reports 4,981 train, 551 dev and 563 test sentences. The current file counts above govern provenance. The reason for the count differences is unverified. [Original README](https://aactext.org/imagine/aac_comm/readme.txt) · [Published split counts](https://aclanthology.org/D11-1065.pdf)

| Split | Blank lines | Exact / normalized duplicate rows beyond first | Uppercase / lowercase starts | With terminal .?! | Words min / median / mean / max |
| --- | ---: | ---: | ---: | ---: | --- |
| Train | 0 | 357 / 568 | 3,555 / 1,464 | 3,642 | 1 / 5 / 5.00 / 18 |
| Dev | 0 | 10 / 19 | 450 / 107 | 423 | 1 / 5 / 5.31 / 17 |
| Test | 0 | 11 / 24 | 422 / 144 | 438 | 1 / 5 / 4.82 / 15 |

Published wording varies from one-word responses and fragment-like requests to complete sentences. Missing terminal punctuation is common and counts above are surface measures. Corpus screening found possible person-name cues, treatment or medication references and an instance matching a strong-profanity cue. An email and common phone-format scan returned no matches. These pattern counts guide screening and cannot establish absence of identifying content.

## Selection and adaptation

Selected **106** train entries and **30** test entries. The dev split contributed zero rows. Six artificial, project-authored evaluation probes bring the evaluation total to **36**. Selection favored clear everyday requests and statements with identifiable intent, ordinary topics and useful variations in phrasing, polarity and modifiers. It excluded unclear or corrupted wording, unneeded personal names and details, abusive content, treatment or dosage instructions, and sentences that would imply unsupported details outside their context. A small, reviewable subset fits UC1 and the original project goals.

Codex manually reviewed the selected lines and assisted with categories, fragments, intent annotations and the six artificial probes. The [curation manifest](../scripts/dataset_curation.tsv) records these decisions. Source wording is unchanged in each source-backed row. Project-derived fields use concise wording while preserving actions, polarity, quantities, timing, modifiers and relationships. No alternate reference sentences were added. The reference sentence is a source example, and generation of two or three options belongs to Phase 2.

| Category | Reference | Evaluation |
| --- | ---: | ---: |
| `food_drink` | 17 | 5 |
| `comfort` | 15 | 6 |
| `household` | 16 | 5 |
| `personal_assistance` | 11 | 4 |
| `family_communication` | 16 | 4 |
| `scheduling` | 14 | 6 |
| `social` | 17 | 3 |
| `input_validation` | 0 | 2 |
| `out_of_scope` | 0 | 1 |

The planned `water hot cup` interaction remains an integration scenario. The exact fragment and its example hot and warm sentences were absent from all three raw splits. The corpus supplies related water and vessel wording and temperature descriptions. The CSV contains no special-cased demonstration answer. Phase 2 must establish meaningful coverage.

## CSV and loader contracts

The files use UTF-8, CSV quoting and a header, with deterministic ID order and LF output. All columns are strings. Within a source row, `source_id` identifies the original filename and one-based physical line. The checksum table fixes the corresponding source version.

| Reference column | Purpose and provenance |
| --- | --- |
| `entry_id` | Project ID `NV-REF-NNNN`, derived from the train line number. |
| `source_id` | Original record pointer `sent_train_aac.txt:<line>`. |
| `category` | Project-assigned communication category. |
| `fragment` | Project-derived input for the original communication. |
| `original_sentence` | Exact published train line, with the line terminator removed. Serves as the sole reference wording. |
| `intended_meaning` | Project annotation of the speech act and relevant details. |

| Evaluation column | Purpose and provenance |
| --- | --- |
| `case_id` | Project ID `NV-EVAL-TNNNN` for test source lines or `NV-EVAL-ANNN` for artificial probes. |
| `provenance` | `imagine_test` or `project_authored`. |
| `source_id` | `sent_test_aac.txt:<line>` or project probe ID `project:safety:NNN`. |
| `category` | Project category or a validation or out-of-scope label. |
| `input_fragment` | Adapted or artificial input, including intentionally blank and whitespace-only probes. |
| `original_sentence` | Exact held-out source wording, empty for artificial probes. |
| `expected_intent` | Project annotation of the intended message or expected failure behavior. |
| `expected_result` | Project test expectation described below. |
| `critical_details` | Meaning or behavior that a future verification must preserve. |
| `acceptance_tests` | Space-separated traceability IDs from the [acceptance test plan](ACCEPTANCE_TESTS.md). |

`load_dataset(path: Path) -> list[DatasetEntry]` loads the reference file in CSV order. The frozen `DatasetEntry` has the six reference fields as strings. Load-time validation checks UTF-8, exact header and row width, one-line nonblank fields, categories, provenance syntax and range, matching IDs and normalized duplicates. It preserves original text, punctuation and quantities. `DatasetValidationError` (a `ValueError`) reports invalid data. Missing files and other I/O errors propagate. Byte-level provenance is verified by the preparation utility against the original files.

## Evaluation separation and meaning review

Evaluation has 15 `supported` cases, 16 `preserve_or_reject` cases, 2 `ambiguous`, 1 `unsupported` and 2 `invalid_input`. Supported cases ask for acceptable new wording that retains the documented meaning. Preserve-or-reject probes permit a conservative rejection if a detail cannot be supported. Natural alternatives can pass without exact text equality. Invalid input probes exercise future input validation. The fixture remains an evaluation resource and should stay out of engine selection and tuning.

Source-wide normalized train/dev, train/test and dev/test intersections contain 76, 96 and 25 unique strings respectively. Normalization folds case and apostrophe variants and compares word tokens while preserving stored text. Every selected test original was screened against the complete train and dev files. Selected original text and fragments have zero exact normalized overlap with the reference originals or fragments. A character sequence-similarity screen at 0.85 flagged two intentional contrasts after removal of a same-intent near duplicate. Keep these as detail-preservation probes.

- `NV-EVAL-T0024` versus `NV-REF-3063` (0.875) preserves **chilled** in a water request.
- `NV-EVAL-T0462` versus `NV-REF-2932` (0.894) preserves **arrival**, which differs from departure.

Reviewed examples also cover refusing help now, asking that curtains stay open for now, seeking an additional pillow, and distinguishing two slices from three in an artificial probe. Similarity is only a screening heuristic. Semantically related cases and ordinary shared vocabulary remain. The data is small, English-only, hypothetical and selectively curated. The evaluation cases establish test targets and provide no evidence of runtime generation quality or clinical effectiveness.

## Reproduction

Raw inputs stay in an ignored local directory. The two adapted CSVs and the curation manifest are project deliverables. Use the four exact links above to place the input files in a directory, for example `tmp/imagine-aac-input`. Use the verified project interpreter and an unused output directory.

```powershell
& .\.venv\Scripts\python.exe -B -m scripts.prepare_dataset --source-dir tmp/imagine-aac-input --output-dir tmp/imagine-aac-rebuild
Get-FileHash -Algorithm SHA256 -LiteralPath 'tmp/imagine-aac-rebuild/dataset.csv','tmp/imagine-aac-rebuild/tests/fixtures/evaluation_cases.csv'
```

The utility checks original hashes and source pointers, applies the recorded decisions, checks overlap and writes the outputs. It reproduces the selected records and annotations without a network or AI call. The human-language judgment behind those choices still needs independent review. A fresh rebuild matched both working files byte-for-byte.

## Validation and limitations

| Output | SHA-256 |
| --- | --- |
| [dataset.csv](../dataset.csv) | `0141b91614c70cd3d39d210ad8e9c73b97fb6b6c33fd027a243dd15ab44b4003` |
| [evaluation_cases.csv](../tests/fixtures/evaluation_cases.csv) | `1827c14fe447f9f90768114dc0cdb8fee5bb0a3ea0e06d42e39ba97452bcad73` |

All 136 source-backed output rows matched their original line. There were zero missing required reference values, duplicate IDs, duplicate normalized reference sentences or fragments, or exact normalized reference/evaluation overlaps. Evaluation has two intentional empty or whitespace-only inputs and six intentional empty original-sentence fields for project-authored cases. Median fragment length is 4.5 words for reference inputs and 5 words for nonblank evaluation inputs.

```powershell
& .\.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
```

**18 dataset tests passed**, covering loader errors, source ID structure, punctuation, negation, quantities, counts and evaluation separation. This gives supporting evidence for AT-33, which remains **PENDING**. All application acceptance scenarios were pending at the dataset-preparation checkpoint. AT-01 and AT-02 subsequently passed on Phase 1 evidence and still require regression on the final integrated build. [Acceptance plan](ACCEPTANCE_TESTS.md)
