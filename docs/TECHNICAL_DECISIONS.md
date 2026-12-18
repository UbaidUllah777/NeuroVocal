# NeuroVocal technical decisions

## Agreed direction

Use a small modular Python application. Streamlit provides the UI, Jupyter provides a reproducible walkthrough, and a CSV backs lightweight generation. Automated core tests and manual browser tests cover the flow. Keep dependencies minimal and use a dedicated local `.venv`. Keep core validation, generation and state logic separate from widget code so the app and notebook can exercise the same behavior. Use the existing Git branches and actual client-device text-to-speech.

Streamlit replaces the proposed mobile-first responsive React implementation because a single Python stack reduces UI integration and setup work for a small prototype. Phone-browser use remains mandatory. Verify layout, controls, keyboard behavior and speech on the intended devices. Formal Product Owner/team approval for this substitution is pending.

Use fictional inputs for demos and tests. Publish external reference data only with verified reuse and redistribution rights. Keep secrets, student IDs, private contact details, private course materials and identifiable records out of committed files and evidence. Check screenshots and notebook outputs before sharing. The prototype needs no service split, database, sign-in, paid API or large-model training.

## Frozen Phase 2 decision

Ubaid authorized completing the academic integration with the existing engine. Keep the public suggestion contract below stable for Nami. The Phase 1 proposals and handover instructions below describe the starting design. Generate has replaced Check message. See the [current application contract](HANDOVER_LOG.md#phase-2-handover-to-nami).

On a valid request the app loads the approved CSV. The deterministic rules in `reference_evidence.py` match reviewed content across category, fragment, original sentence and intended meaning. Removing the close-window evidence in memory disables that request. Of 106 rows, 80 supply evidence. The engine supports 77 reference fragments (72.64%) and rejects 29. These are development measurements.

`semantic_parser.py` maps supported constructions to structured frames. `sentence_realizer.py` constructs and reads back options. `suggestion_engine.py` compares frames and filters duplicates. It returns two or three verified alternatives, clarification, conservative rejection or safe failure. Shared grammatical assumptions can miss an incorrect interpretation. Vocabulary and combinations are limited. There is no trained neural language model or embedding retrieval.

### Evaluation and disposition

| Measurement | V1 | Independent V2.0 |
| --- | ---: | ---: |
| Cases executed | 36 | 60 |
| Supported generation | 0/15 | 0/30 |
| Suggestions returned | 0 | 0 |
| Preliminary policy subtotal | 19/36 | 9/60 (15%) |

The [historical V1 report](GENERATION_EVALUATION.md) belongs to `11ca331042d4bd3ec4f7e426ffc5d7eaf980b6eb`. Its evaluator's structural expression incorrectly excluded the letter n. That downstream defect cannot explain zero generated options. The two evaluations used different sets. Policy counts include rejection and validation, so comparing them as sentence accuracy would mislead.

Frozen V2 (`628312d0b37b953c1499c2d733f207587d406d10`) returned unsupported for all 56 nonblank inputs. Meaning-preservation generation was 0/15, ambiguity handling 0/6, unsupported handling provisionally 5/5 and invalid prevention 4/4. Sentence-level correctness is undefined. The team target of 24/30 supported cases failed. The 509 regression checks do not demonstrate generalization. Ubaid recommends withholding credit for all 15 preservation rejections pending Ved's human review. Cases are now exposed. Any separately authorized redesign after integration requires fresh independent evidence.

## Verified Step 3 development environment

On Windows, the dedicated `.venv` runs Python 3.13.7 with pip 25.2 and excludes the base interpreter's site-packages. Use `.venv\Scripts\python.exe` explicitly for dependency and tooling commands. [requirements.txt](../requirements.txt) pins the four verified direct dependencies.

| Package | Verified version | Purpose |
| --- | --- | --- |
| Streamlit | 1.68.0 | Browser UI |
| ipykernel | 7.4.0 | Python notebook kernel, including VS Code notebook execution |
| nbconvert | 7.18.0 | Notebook execution and HTML export |
| pytest | 9.2.0 | Automated tests |

Use the standard library for CSV, paths, data classes, regular expressions, JSON, validation and timing. Keep transitive packages such as NumPy and pandas out of the direct list unless a project feature needs them. Later developers can add justified dependencies through reviewed changes. Generation and speech dependencies belong to their implementation phases. Clean-environment reproduction remains a final delivery check.

Imports and `pip check` succeeded. Headless Streamlit on localhost, notebook execution with a temporary local kernel and HTML export, and a deterministic pytest case all completed. See the [handover log](HANDOVER_LOG.md#phase-1-step-3--reproducible-python-environment) for observed outcomes and warnings. Application acceptance remains pending.

## Proposed future repository structure

The following proposals and Phase 2 instructions record the Phase 1 plan. See the [README](../README.md) for the implemented layout.

```text
NeuroVocal/
    app.py
    NeuroVocal.ipynb
    dataset.csv
    README.md
    requirements.txt
    TEAM_PLAN.md
    .gitignore
    src/
        __init__.py
        input_processing.py
        dataset_loader.py
        suggestion_engine.py
        message_state.py
        text_to_speech.py
    tests/
        fixtures/
            evaluation_cases.csv
        test_input.py
        test_dataset.py
        test_suggestions.py
        test_message_state.py
        test_text_to_speech.py
    scripts/
        prepare_dataset.py
        dataset_curation.tsv
    docs/
        PROJECT_REQUIREMENTS.md
        TECHNICAL_DECISIONS.md
        ACCEPTANCE_TESTS.md
        HANDOVER_LOG.md
        DATASET_SOURCE.md
```

The current Phase 1 files are listed in the [README](../README.md#repository-structure). Guest access, fragment validation and the dataset foundation are implemented. The proposed layout above also includes later-phase modules and tests.

## Proposed developer integration contract

### Ubaid — input and dataset

```python
def validate_fragments(raw_text: str) -> InputValidationResult:
    ...

def load_dataset(path: Path) -> list[DatasetEntry]:
    ...
```

The [Step 7 validator](../src/input_processing.py) is independent of Streamlit. Its frozen `InputValidationResult` has `is_valid: bool`, `normalized_text: str` and `error: str | None`. The policy is `" ".join(raw_text.split())`. It removes surrounding Python whitespace and replaces internal runs with one ASCII space. Order, capitalization, negation, quantities, punctuation, apostrophes and other Unicode characters are preserved. Empty normalized text yields an invalid result, an empty string and a short instruction. Valid results have `error=None`. Dataset duplicate normalization stays confined to dataset comparisons.

The guest screen uses **Check message** as a temporary validation action. It stores the checked raw text with its result in the guest session. When the committed widget value differs, the screen discards the old result. The screen hides prior feedback while the input is focused. **Clear** empties the field and removes the validation result, including normalized text. **Generate suggestions** stays disabled until Phase 2 integration.

On each future Generate action, Sukhchain reads the current raw `message_fragments` and calls `validate_fragments`. If invalid, show `error` and return before the engine call. If valid, pass that call's `normalized_text` to the engine. A result saved by Check message cannot stand in for validating the current input. Sukhchain may remove Check message after integrating generation. Verify blank and whitespace-only engine-call prevention with the actual engine before accepting AT-03 or AT-04.

The [Step 4 loader](../src/dataset_loader.py) implements `load_dataset(path: Path) -> list[DatasetEntry]` using `pathlib.Path` and the standard library. Each frozen `DatasetEntry` contains `entry_id`, `source_id`, `category`, `fragment`, `original_sentence` and `intended_meaning` as strings. The loader validates the UTF-8 CSV and record constraints, preserves text and returns CSV order. Invalid data raises `DatasetValidationError`, a `ValueError`. Missing files and other I/O errors propagate. The [data contract](DATASET_SOURCE.md#csv-and-loader-contracts) records provenance and validation limits.

### Phase 2 handover for Sukhchain

#### Start from the reviewed foundation

Start Phase 2 after Phase 1 is reviewed and the authorized merge into `main` is complete. Confirm access, synchronize the existing `sukh_sentence_generation` branch with the latest reviewed `main`, and verify the repository, upstream, working tree and your Git author and committer before making changes. Preserve the pinned environment, current application behavior, approved reference and evaluation files, and the notebook's existing content and outputs. Extend the notebook in the reserved generation section.

From the repository root, rerun the 47-test baseline with the project's Python 3.13.7 `.venv`.

```bash
./.venv/Scripts/python.exe -B -m pytest -ra -p no:cacheprovider
```

#### Input and reference contracts

```python
def validate_fragments(raw_text: str) -> InputValidationResult:
    ...

def load_dataset(path: Path) -> list[DatasetEntry]:
    ...
```

`InputValidationResult` exposes `is_valid: bool`, `normalized_text: str` and `error: str | None`. On every actual Generate action, read the current raw `message_fragments`, call `validate_fragments`, and display the error and return before the engine call if invalid. Pass only the current call's `normalized_text` to the engine when valid. The saved Check message result can be stale. Remove the temporary Check message control once Generate handles validation.

`DatasetEntry` exposes `entry_id`, `source_id`, `category`, `fragment`, `original_sentence` and `intended_meaning`, all strings. Each row supplies one original reference sentence and its intent annotation. The runtime engine must produce two or three distinct complete options for supported input. Preserve source identifiers and use the existing loader and [dataset contract](DATASET_SOURCE.md#csv-and-loader-contracts).

#### Proposed suggestion contract

```python
def generate_suggestions(
    fragments: str,
    dataset: Sequence[DatasetEntry],
) -> SuggestionResult:
    ...
```

| `SuggestionResult` field | Type and invariant |
| --- | --- |
| `status` | One of `success`, `unsupported`, `ambiguous` or `error`. |
| `suggestions` | `list[str]`. Two or three distinct, nonempty, complete sentences on success. Empty for all other states. |
| `message` | `str \| None`. Helpful explanation or retry guidance for non-success states. |
| `elapsed_ms` | `float`. Actual elapsed run time in milliseconds. |

Sukhchain selects and implements the algorithm. Keep the core callable independent of Streamlit widgets where practical. Preserve negation, quantities, requested actions, modifiers and important facts. Similarity is a retrieval signal and does not establish equivalent meaning. Return `unsupported` when the reference data cannot support the input, `ambiguous` when a clear safe interpretation is unavailable, and `error` when generation fails. Show loading and actionable failure states in the app.

#### Evaluation and integrated checks

Use the reference data and separate development examples to choose and tune the approach. Reserve the 36 cases in [the held-out fixture](../tests/fixtures/evaluation_cases.csv) for evaluation where practical. Preserve provenance and report observed meaning preservation, unsupported and ambiguous handling and elapsed time. The approximate three-second target remains to be measured. The source downloads did not contain the exact `water hot cup` input or the illustrative target sentences. Establish meaningful support through the engine and avoid a demonstration-only answer.

Verify AT-03 and AT-04 at the actual engine boundary, including zero engine calls for blank and whitespace-only input. Check generation quality, preservation of critical details, loading and failure states, response time and Clear after generation. Extend and rerun the notebook and regress guest and fragment input behavior. Record actual evidence in the [acceptance plan](ACCEPTANCE_TESTS.md) and [handover log](HANDOVER_LOG.md). Nami owns selection, editing, approval and client-device speech in Phase 3.

### Nami — message state and speech

Keep current fragments, current suggestions, selected suggestion, editable text, a current message revision and an approval snapshot or equivalent. Each approval binds the exact editable text and the current revision. A revision changes when the user changes the message context. Clearing approval is immediate.

| Event | State and speech behavior |
| --- | --- |
| Input changed | Advance revision and clear approval, old suggestions, selection and editor content. |
| Generation requested and suggestions generated or refreshed | Advance the revision and invalidate approval when generation starts. Clear the prior selection and editable text. Apply results only to the request that is still current. On failure, display the result message and leave options empty. |
| Suggestion selected | When the selection changes, advance the revision, clear approval, copy the option into the editor and highlight it. Reselecting the same option preserves the editor and approval state. |
| Final text edited | Preserve the user's edit, advance the revision and clear approval. Restoring earlier wording still requires fresh approval. |
| Message confirmed | For nonblank text, save the exact text and current revision. Confirmation stays silent. |
| Reset | Advance the revision, clear approval and return the input, suggestions, selection and editor to their initial state. |
| Speak requested | Handle only an explicit Speak action. Independently check that the current text is nonblank and its exact text and revision match the approval. Submit the validated snapshot for playback or reject the request silently with user-facing guidance. |

Text equality alone cannot make an earlier approval valid again. Page load, generation, selection, editing and confirmation stay silent. The Speak button reflects valid approval, and the speech execution path enforces the same condition independently of the UI. The speech component receives only a validated approved-message snapshot or equivalent and must produce actual audible output on the intended client device. Report a helpful error when speech is unavailable or playback fails. A server-side speaker does not establish phone-browser playback. Nami will evaluate the speech mechanism in Phase 3 using real device checks.

## External dataset and evaluation

Step 4 selected Imagine AAC by Keith Vertanen and Per Ola Kristensson under CC BY 4.0. Its human-authored utterances depict hypothetical communication situations. The 106 reference entries use the original train split. The separate evaluation file holds 30 test-split cases and six identified artificial probes. The [dataset source](DATASET_SOURCE.md) documents original wording, source IDs and hashes, adaptations, the two reviewed near matches and reproduction.

Each row has one original sentence and an intent annotation. See the [frozen decision](#frozen-phase-2-decision) for the measured outcomes.

## Generation approaches for Phase 2

| Approach | Reliability and semantic safety | Runtime, dependencies, integration and reproducibility |
| --- | --- | --- |
| Controlled sentence templates | Predictable for covered intents and slots. Unmodeled phrasing can be rejected. Templates need checks for negation and modifiers. | Low expected overhead and few dependencies. Straightforward integration. Coverage requires hand-curated rules, which can be versioned and replayed. |
| Curated fragment matching and retrieval | Auditable suggestions from reference rows. Near matches can misread meaning unless critical details are checked and ambiguity can be rejected. | Suitable for a small CSV with minimal dependencies. Matching rules and the reference file can be reproduced locally. |
| TF-IDF and cosine similarity | Can rank unseen surface variations. Similarity alone cannot establish compatible meaning, especially after a change in negation or quantity. | Adds vectorization and potentially a library. A small corpus may be fast. Fix preprocessing, reference data and versions for repeatability. |
| Lightweight pretrained language model | Broader phrasing flexibility with less predictable output. Needs strict validation against invented details and stronger fallback checks. | Model weights and runtime add download size, latency variation and integration effort. Reproduction depends on pinning the model and environment. |

These were design alternatives. Changes to negation, quantities or other intent details remain unacceptable. The approximate application target remains three seconds.

## Decisions and evidence still pending

- Confirm the Streamlit substitution with the Product Owner/team and repeat the phone-browser checks on the final integrated build.
- Koushik still needs to decide on the bounded beverage convention (interpreting fragments such as `water hot cup` as requests for the speaker) and separately on product acceptance.
- Ved reviews meaning and recovery guidance. Ubaid reviews the Phase 2 PR before merge. Nami verifies client speech after integration. Record the final device and timing checks in the [acceptance matrix](ACCEPTANCE_TESTS.md).

## Phase 3 design and future migration

Message state and the speech gate are plain Python with no Streamlit imports. Streamlit only maps widget events to `src.message_state` transitions and renders the result. Speech runs in the guest's browser through the Web Speech API. The server never produces audio and never needs a speech dependency. iOS Safari only allows speech that starts inside a user gesture, so a silent primer runs on the Speak tap itself. Confirm never touches speech.

The planned stack is Next.js, Django, Redis and PostgreSQL. This design maps onto it as follows:

| Concern | Prototype | Planned stack |
| --- | --- | --- |
| Transitions and approval rules | `src/message_state.py` | Imported unchanged by Django services or views |
| Speech gate | `request_speech` in `src/text_to_speech.py` | Django endpoint that returns the approved snapshot or a refusal |
| Per-guest session state | `st.session_state` | Redis, keyed by guest session, with the revision as an optimistic-concurrency check |
| Saved phrases and history (E7, future backlog) | Not stored | PostgreSQL |
| Interface and speech playback | Streamlit with Web Speech API | Next.js client components using the same Web Speech API and design tokens |

**Voice choice.** `pickVoice` in [text_to_speech.py](../src/text_to_speech.py) runs in the browser. It ranks English voices by natural or neural, then premium, then enhanced, then the user's English region, and excludes novelty voices. Cloud voices (`localService` false) send message text to Google or Microsoft and are excluded unless `allow_network_voices=True`. For more realistic voices in the planned stack, self-hosted Kokoro-82M (Apache-2.0 weights) keeps text on the team's server. Cloud free tiers such as Azure AI Speech F0 would need team approval for sending users' messages to a third party.

### Browser approval and voice selection · December 16

A successful confirmation creates a unique ID tied to the message revision. Both the queued server response and the browser tap must match it. Capture listeners revoke pending speech on edits, Clear, generation, selection and reconfirmation. Editing and restoring identical wording cannot reset that revocation. The script gives the gesture primer up to 1.5 seconds, then checks the live fields again and dispatches. A late primer delays the message but does not fail it. When the browser has withdrawn an approval that the server still holds, `data-nv-stale` on the page body hides the approval and greys out Speak. A detached playback element cancels pending work.

Only an explicit local English voice is eligible under the app's default policy. A missing or unknown locality flag is insufficient. The script checks for changes to the voice list while queued and cancels if the selected local voice disappears. These checks rely on the browser's voice metadata and cancellation API. They cannot retract audio already played.

Chrome for Android reports every system voice as local, because [Chromium's Android code](https://github.com/chromium/chromium/blob/main/content/browser/speech/tts_android.cc) never marks one as remote. The local-voice rule therefore does not block Android, but it also cannot detect an Android speech engine that uses the network. Check the phone's text-to-speech settings during AT-13.
