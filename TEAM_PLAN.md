# NeuroVocal team plan

NeuroVocal is an accessible communication prototype for Conestoga College's SENG8100 Agile Software Prototyping course, Portfolio 3. The team will deliver the full seven-story UC1 journey, from guest access and fragmented input to speaking the user's exact approved sentence. **AI suggests. The user decides.**

See the [project requirements](docs/PROJECT_REQUIREMENTS.md) for the rubric, original story map, story acceptance criteria and submission requirements.

## Sprint 1 — Express a Message

Enable Daniel to enter a few words, receive sentence suggestions, select and edit a message, explicitly confirm the final wording and speak only the approved message through a working NeuroVocal prototype.

The planned window is December 12–16, 2026, in America/Toronto. Dates below are internal targets. Arya will confirm actual sprint dates and statuses using the [official NVFINAL board 34](https://conestogac-team-pfe36f8u.atlassian.net/jira/software/projects/NVFINAL/boards/34/backlog). The technical plan uses the existing Jira stories.

| Original ID | Jira issue | Story | Points | Owner | Target | Original dependencies |
| --- | --- | --- | ---: | --- | --- | --- |
| NV-07 | NVFINAL-1 | Start on my phone, no account | 3 | Ubaid | Dec 13 | None |
| NV-01 | NVFINAL-2 | Type fragments into one big box | 3 | Ubaid | Dec 13 | NV-07 |
| NV-02 | NVFINAL-3 | Generate 2–3 complete options | 8 | Sukhchain | Dec 14 | NV-01 |
| NV-03 | NVFINAL-4 | Tap the sentence that matches | 2 | Nami | Dec 15 | NV-02 |
| NV-06 | NVFINAL-5 | Edit a suggestion before confirming | 3 | Nami | Dec 15 | NV-03 |
| NV-05 | NVFINAL-6 | Nothing spoken until confirmed | 2 | Nami | Dec 15 | NV-03 and NV-06 |
| NV-04 | NVFINAL-7 | One big Speak button | 3 | Nami | Dec 15 | NV-05 |

Seven stories total **24 points**. Ubaid owns **6**, Sukhchain **8** and Nami **10**. The original backlog contains 38 stories and 142 points. The future backlog contains 31 stories and 118 points. Individual contribution records use actual work and evidence. Estimates remain planning data.

## Team roles and branches

| Contributor | Role and responsibilities | Development branch |
| --- | --- | --- |
| Ubaid Ullah | Developer and technical lead. Owns the foundation, repository, dataset preparation, initial notebook and Streamlit app, NV-07 and NV-01, technical coordination and independent reviews. | `ubaid_guestaccess_fragmentinput` |
| Sukhchain Singh | Developer. Owns NV-02, the dataset-backed engine, generation UI integration, notebook extension, quality and meaning-preservation testing, and handover to Nami. | `sukh_sentence_generation` |
| Nami | Developer. Owns NV-03, NV-06, NV-05 and NV-04, including actual speech, final app and notebook integration, and end-to-end testing. | `nnamdi_text_to_speech` |
| Arya Patel | Single accountable Scrum Master. Owns the official Jira board, genuine status transitions, Daily Scrum coordination, Sprint Review and Retrospective facilitation, board evidence and PDF, and the Jira walkthrough. | — |
| Koushik Balne | Single accountable Product Owner. Owns product vision, persona, backlog priorities, MVP scope, product acceptance, scope refinements, next sprint priorities and slides coordination. | — |
| Ved Vishal Patel | Product Owner support and QA coordinator. Owns independent acceptance testing, defect reporting, tester feedback, product validation, Scrum Summary and submission checks. | — |

## Development phases

Technical work goes from Ubaid to Sukhchain to Nami. Independent QA and documentation preparation can run in parallel.

### Phase 1 — Ubaid, December 13, 2026

1. Verify and initialize the repository.
2. Write the project plan and technical integration contract.
3. Set up the development environment.
4. Prepare and document the dataset and separate evaluation cases.
5. Create the initial notebook.
6. Implement NV-07 guest access.
7. Implement NV-01 fragment input.
8. Run tests.
9. Update documentation and obtain independent review.
10. Hand over through GitHub.

### Phase 2 — Sukhchain, December 14, 2026

Phase 1 merged. Sukhchain integrated the frozen engine, tests, notebook and documentation. Independent generation quality failed. Ubaid authorized completing this bounded prototype while NVFINAL-3 remains open. Ubaid independently reviews the Phase 2 pull request and merges only after approval.

### Phase 3 — Nami, December 15, 2026

After Ubaid merges Phase 2, synchronize `nnamdi_text_to_speech` with approved `main`. Implement selection, editing, confirmation and invalidation, then integrate actual client-device speech. Complete the app and notebook integration, run end-to-end tests, submit for Ubaid’s independent review and let him merge the approved increment. The team then verifies the complete prototype. Further generation improvements require separate authorization after integration.

**Status, December 16.** Nami implemented NV-03, NV-06, NV-05 and NV-04 on `nnamdi_text_to_speech`, starting from `main` at `a1b727c`, and completed notebook Sections 14–18. 635 automated tests pass, and the notebook runs all 23 code cells without errors. Headless Chrome completed the journey with the mouse and with the keyboard only, and was rerun after the review fixes. Still open: audible speech, device failure handling and touch targets on a physical phone with Ved (AT-13, AT-18, AT-28), Ved's manual keyboard run (AT-29), Ubaid's review and merge, and team acceptance. See the [Phase 3 handover](docs/HANDOVER_LOG.md#phase-3--selection-editing-confirmation-and-speech).

### Phase 4 — Whole team, December 16, 2026

Ved runs independent acceptance testing. Koushik reviews product acceptance and confirms the resulting backlog refinement. Arya facilitates a genuine Sprint Review and Retrospective and verifies the Jira board and burndown. The team prepares the three PDFs, presents, audits the final technical deliverables and submits. The official academic deadline is pending confirmation.

## Developer integration contract

- **Ubaid supplies validated input and reference data.** The fragment validator returns validation status, meaning-preserving normalized text and a helpful error when needed. The dataset loader returns typed entries from the agreed CSV schema.
- **Sukhchain consumes validated fragments and reference data.** The engine returns a status, sentence options, a user-facing message and measured elapsed time. The app handles loading, unsupported intent, ambiguity and errors.
- **Nami consumes successful options and owns message state and speech.** Selection populates the editor. Approval binds exact text to its current revision. A separate Speak action revalidates that binding before output to the client device.

The [technical decisions and integration contract](docs/TECHNICAL_DECISIONS.md) define signatures, result fields, state transitions and handover dependencies.

## GitHub workflow

Keep the four existing branches, including `main`. Each developer starts from the latest independently reviewed `main` on their assigned branch and uses their own verified Git identity. Review actual diffs and test evidence before an authorized merge into `main`. Coordinate shared-file changes to the app and notebook at handover. Record technical preparation in the handover log using the existing sprint stories for traceability.

Before handover, verify the repository, branch, author, latest commit, working tree, actual changes and results. Record the pull request review, authorized merge, updated `main`, reproducibility check and outstanding cross-phase tests. Verify teammate access before teammate handover. Local Phase 1 development can proceed while access is pending.

## Definition of Done

A story is Done when it is implemented, meets its original acceptance criteria, passes relevant automated and manual tests, receives independent code review, and has its applicable pull request merged. The functionality must work in the integrated build, documentation must be current, and the team must review the working result and genuine evidence.

A technical handover can be approved while cross-phase acceptance is pending. For example, NV-01 can remain In Progress after the input UI is implemented until blank-input blocking is verified with actual generation integrated. The MVP also requires the complete journey, keyboard and button usability, exact approved speech, zero unapproved speech and a team demonstration review. Use the [acceptance test plan](docs/ACCEPTANCE_TESTS.md) to capture evidence.

## Deliverables and current status

See the [Phase 2 handover](docs/HANDOVER_LOG.md#phase-2-handover-to-nami) for current results. The step records below describe the Phase 1 build at each review.

The technical submission includes the public repository, a working Streamlit app, an executed notebook, the CSV and its actual source documentation, source and tests, README instructions and dependency requirements. The team will submit slides, board and Scrum Summary PDFs, plus genuine Jira evidence, the recording link and contribution records. See the [submission requirements](docs/PROJECT_REQUIREMENTS.md#presentation-and-submission).

Steps 1–3 are **PASS** per the supplied independent review. The isolated Windows `.venv` uses Python 3.13.7 and pip 25.2. [Direct dependencies](requirements.txt) pin Streamlit 1.68.0, ipykernel 7.4.0, nbconvert 7.18.0 and pytest 9.2.0. All four imports and `pip check` succeeded. Streamlit returned local HTTP 200 and shut down cleanly, the `.venv` kernel evaluated a temporary notebook and exported HTML, and pytest passed one temporary test.

Step 4 is **PASS**. Imagine AAC is the selected external dataset. The CC BY 4.0 adaptation has 106 source-backed reference entries and 36 evaluation cases, including 30 held-out source cases. The independent reviewer verified the source and reran the 15 tests that run without the project CSVs. The complete local suite passed all 18 tests at Step 4 and again at Step 5. See the [dataset source and contract](docs/DATASET_SOURCE.md) for provenance, reproduction and limitations.

Step 5 is **PASS** per the supplied technical review. The initial [NeuroVocal.ipynb](NeuroVocal.ipynb) had 23 cells, including 18 Markdown cells and five code cells. The reviewer checked the syntax of all five code cells. All five ran locally with `.venv` on Python 3.13.7 with zero cell errors. A minimal local copy produced identical outputs and a temporary HTML export succeeded.

Step 6 is **PASS** per the supplied technical review. The reviewer inspected Ubaid's physical-phone evidence of direct guest access, readable layout, on-screen keyboard and successful typing. AT-01 and AT-02 are approved on the Step 6 build. Repeat the checks on the final integrated build. NVFINAL-1 still requires code review, an authorized merge and team review.

Step 7 is **PASS** per the supplied technical review. Ubaid's six physical-phone screenshots support blank-input feedback, valid input, removal of stale feedback, Clear and fresh entry. The whitespace-test screenshot shows the validation error, and automated tests verify the whitespace input itself. Generate remained disabled. See the [handover evidence](docs/HANDOVER_LOG.md#phase-1-step-7--fragment-input).

Step 8 is **PASS** per the supplied independent review. All 47 tests passed locally. Localhost Chrome verified the full current input workflow, a second concurrent guest and two emulated phone widths. The current notebook has 25 cells, including seven code cells whose saved outputs were reproduced. Both CSVs rebuilt byte-for-byte, with 136 source-backed rows verified. The reviewer confirmed the four remote branch tips. See the [regression evidence](docs/HANDOVER_LOG.md#phase-1-step-8--regression-testing).

Step 9 is **PASS** per the independent review recorded in the Step 10A checkpoint. The [README](README.md) documents the Phase 1 build, setup, running the app and notebook, testing, scope and attribution. The [Phase 2 handover](docs/TECHNICAL_DECISIONS.md#phase-2-handover-for-sukhchain) specifies the existing input and dataset contracts, the proposed engine contract and the integrated checks.

Phase 1 is now on `main`. The [acceptance matrix](docs/ACCEPTANCE_TESTS.md) tracks current evidence and remaining checks. Arya still needs to verify official Jira records and document the Sprint Review. Ved’s human assessment and Koushik’s product decision remain pending.
