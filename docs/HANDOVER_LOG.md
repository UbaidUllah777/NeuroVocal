# NeuroVocal handover log

This log records verified checkpoints and pending cross-phase work. **PASS** means independently verified. **PENDING** means incomplete. **BLOCKED** means awaiting a necessary dependency, permission or information. **FAIL** means attempted verification failed.

For current integration instructions see the [Phase 2 handover](#phase-2-handover-to-nami). Phase 1 entries record what was known at each step.

## Phase 1, Step 1 — repository setup

**PASS.** Independent approval is recorded in the supplied Step 2 checkpoint. The author attribution correction has been applied. Ubaid Ullah is the active developer on `ubaid_guestaccess_fragmentinput`, tracking `origin/ubaid_guestaccess_fragmentinput`. The effective author and committer are Ubaid Ullah using the verified GitHub `noreply` address from the original commit. Both identity values come from repository-local `.git/config`.

The public repository is [UbaidUllah777/NeuroVocal](https://github.com/UbaidUllah777/NeuroVocal). The verified HEAD and upstream were `470bfe5ea8717c17a8c2dcd4165cfa3d0fe742ae`, with zero commits ahead or behind. Read-only preflight confirmed the same live hash for `main`, `ubaid_guestaccess_fragmentinput`, `sukh_sentence_generation` and `nnamdi_text_to_speech`. The only tracked file was the original `README.md`. The root `.gitignore` from Step 1 was present as the only untracked file at preflight.

At the Step 1 checkpoint, base Python 3.13.7 and pip 25.2 were available and the local `.venv` was absent.

## Phase 1, Step 2 — project plan and technical contract

**PASS.** Independent approval of the five planning documents is recorded in the supplied Step 3 checkpoint. Start with the [team plan](../TEAM_PLAN.md), then review the [project requirements](PROJECT_REQUIREMENTS.md), [technical decisions](TECHNICAL_DECISIONS.md), [acceptance test plan](ACCEPTANCE_TESTS.md) and this log. The contracts remain proposed. The seven Jira stories have no verified completion. Arya confirms their actual statuses using the official board.

## Phase 1, Step 3 — reproducible Python environment

**PASS.** Independent approval is recorded in the supplied Step 4 checkpoint. The isolated Windows `.venv` uses Python 3.13.7 at `.venv\Scripts\python.exe` and pip 25.2 from `.venv\Lib\site-packages`. Git ignores the environment. The [direct requirements](../requirements.txt) pin Streamlit 1.68.0, ipykernel 7.4.0, nbconvert 7.18.0 and pytest 9.2.0.

| Environment check | Observed outcome |
| --- | --- |
| Dependency installation, imports and CLI | PyPI wheel installation succeeded. All four direct imports resolved inside `.venv`. Streamlit, Jupyter, nbconvert and pytest CLIs ran. `pip check` reported `No broken requirements found.` |
| Streamlit | The temporary app rendered the expected text under AppTest. The headless localhost server returned HTTP 200 with `ok`, then exited with code 0 and closed its port. |
| Jupyter | An ephemeral kernel specification launched `.venv\Scripts\python.exe`. nbconvert executed `6 * 7` and recorded `42`, then exported HTML containing the output. |
| pytest | One temporary arithmetic test passed. |

All smoke files and the temporary kernel specification were removed. Streamlit AppTest emitted a bare-mode `ScriptRunContext` notice. Jupyter emitted a Windows Proactor selector fallback warning and a kernel TCP encryption notice during the local smoke run. Each check completed successfully. At Step 3 all 33 application acceptance scenarios were **PENDING**.

## Phase 1, Step 4 — external dataset preparation

**PASS.** The supplied Step 5 checkpoint records technical approval. The independent reviewer verified the external source and reran the 15 loader tests that run without the project CSVs. The three file-dependent tests are part of the complete local suite of 18 passing tests. Imagine AAC is the selected human-authored corpus under CC BY 4.0. The [dataset source documentation](DATASET_SOURCE.md) records attribution, source hashes, 106 reference entries, 30 held-out plus six artificial evaluation cases, and the six-field loader contract. The rebuild reproduced both CSVs byte-for-byte and all 136 source-backed rows matched their originals. AT-33 has supporting evidence.

Sukhchain will receive the reference CSV, loader, separate evaluation fixture, curation manifest and dataset checks after the reviewed foundation is handed over. Phase 2 will choose the generation algorithm, handle unsupported and ambiguous inputs, produce two or three meaning-preserving options for supported inputs and measure performance. The source corpus does not contain the exact planned demonstration wording. Coverage of that flow remains open.

## Phase 1, Step 5 — initial Jupyter notebook

**PASS.** The supplied Step 6 checkpoint records technical approval and an independent syntax check of all five code cells. At Step 5, [NeuroVocal.ipynb](../NeuroVocal.ipynb) had 18 numbered Markdown sections and five code cells, for 23 cells total. nbconvert executed all five code cells in order with the project `.venv` and Python 3.13.7. The notebook loaded 106 reference records, computed seven category counts and word-length statistics, and passed all seven displayed structural checks with zero cell errors. A second run with only the notebook, reference CSV and loader package produced identical outputs. The temporary HTML export succeeded, and the temporary files were removed. Windows emitted a Proactor selector fallback warning and the loopback kernel emitted a TCP encryption notice. Both runs completed.

The local dataset test rerun passed all 18 tests. The approved dataset, fixture, loader, preparation utility, curation manifest and dataset tests were unchanged. The held-out evaluation distribution is documented in aggregate. Runtime evaluation and meaningful support for `water hot cup` remain open. The generation, selection, editing, confirmation and speech sections remain reserved for Sukhchain and Nami. At Step 5 all 33 formal acceptance scenarios were pending, including AT-20 for the final notebook and AT-33 with dataset evidence.

## Phase 1, Step 6 — guest access

**PASS.** The technical reviewer approved Step 6 in the supplied Step 7 checkpoint. That build's [guest screen](../app.py) offered one labelled native text area with the `message_fragments` key. Generate and Clear were disabled, and the suggestions area displayed an empty-state message. Three [AppTest cases](../tests/test_app_guest.py) and 18 dataset tests passed with the verified `.venv`.

Both localhost and the private Wi-Fi listener returned HTTP 200 with `ok` during Step 6 testing. Fresh Chrome rendered the screen without sign-in, and desktop Tab navigation reached the field. Chrome emulation showed no horizontal overflow at 390 × 844 in light mode and 320 × 740 in dark mode.

Ubaid then supplied two physical-phone screenshots that the independent reviewer inspected. They showed direct access without sign-up, a readable screen that fit the viewport, an on-screen keyboard after tapping the field, and successful entry of `Water hot cup`. The phone model, operating system and browser version are unverified. The reviewer approved AT-01 and AT-02 for that build. Both require final integrated regression. NVFINAL-1 passed implementation and phone verification, with independent code review, authorized merge and team review still outstanding. Formal Product Owner/team approval of the React-to-Streamlit substitution remains open.

## Phase 1, Step 7 — fragment input

**PASS.** The supplied Step 8 checkpoint records the independent reviewer's approval of the Phase 1 input implementation. The implemented [fragment validator](../src/input_processing.py) trims and collapses Python whitespace, preserves meaningful characters and rejects blank values with guidance. The guest screen's temporary **Check message** action validates the current field. Changing the committed text discards stale feedback and the normalized value. **Clear** resets the field and removes its validation state. Generation, selection, editing, approval and speech remain later implementation work.

All 47 automated tests passed, including 18 dataset tests, three guest checks, 17 validator cases and nine input integration cases. Desktop Chrome rejected blank and whitespace-only values, accepted valid fragments, reached Check and Clear by keyboard and accepted fresh input after reset. Touch emulation at 390 × 844 in light mode and 320 × 740 in dark mode verified the Check and Clear controls without horizontal overflow. Localhost and the private Wi-Fi listener returned HTTP 200 from the development computer on port 8501. One Windows browser-disconnect notice occurred after successful localhost interaction. Both listeners exited cleanly.

The reviewer inspected six genuine physical-phone screenshots supplied by Ubaid. They show guidance after the empty and whitespace tests, success for `Need water`, removal of prior feedback after editing to `Need water warm`, a cleared field with its placeholder and no feedback, and success for fresh input `No visitors`. The whitespace characters cannot be distinguished visually. Automated cases establish whitespace rejection. Generate stayed disabled. Step 6 evidence already covers guest access and keyboard entry. Phone model, operating system and browser version remain unverified. The screenshots stay private.

[NeuroVocal.ipynb](../NeuroVocal.ipynb) grew from 23 to 25 cells. Eighteen are Markdown and seven are code. All seven ran in `.venv` with zero cell errors, preserving all five original dataset code cells and outputs. A minimal local copy produced identical outputs. The approved dataset and evaluation hashes matched preflight.

In Phase 2, validate fresh raw input on every Generate action. Stop and show the error for invalid results. Pass that call's `normalized_text` to the engine for valid results. Sukhchain may remove Check message once that integration is complete. AT-03 and AT-04 require engine-call prevention evidence, AT-29 requires the integrated keyboard flow, and AT-30 requires post-generation Clear regression. [Acceptance plan](ACCEPTANCE_TESTS.md)

## Phase 1, Step 8 — regression testing

**PASS.** The supplied Step 9 checkpoint records independent approval and verification of all four remote branch tips. The project `.venv` ran Python 3.13.7. All four direct imports and pinned versions matched `requirements.txt`, and `pip check` reported no broken requirements. The local suite passed all 47 tests in 6.54 seconds with zero failures, skips or warnings. The independent reviewer previously reran 15 loader tests and 17 validator tests from supplied source. The local suite covers 18 dataset, three guest-access, 17 validator and nine input integration cases.

Chrome rendered the actual Streamlit app on localhost, with HTTP 200 health checks. Desktop verification covered blank and whitespace rejection, current-input validation, keyboard Check and Clear, removal of stale feedback, clearing an uncommitted draft, fresh entry and isolation between two concurrent guests. Touch emulation passed at 390 × 844 in light mode and 320 × 740 in dark mode without horizontal overflow. Generate stayed disabled. The suggestions area stayed empty and there was no audio or application exception. Observed app traffic stayed on localhost. A minimal copy of the app also checked and cleared input using the installed `.venv`. Both temporary listeners stopped cleanly.

The approved notebook kept its 25 cells and reproduced all seven code outputs in a temporary run from the repository root. A minimal copy without raw downloads or the evaluation fixture produced identical outputs. It loaded 106 references in seven categories, passed seven structural checks and ran eight input examples with zero cell errors. Jupyter emitted a Windows Proactor selector fallback warning and a loopback TCP encryption notice. Temporary execution files were removed.

The loader verified 106 reference records, 36 evaluation cases, required fields, valid source identifiers and unique reference IDs and normalized texts. Exact reference/evaluation overlap was zero. The original corpus hashes matched, all 136 source-backed rows matched their original lines, and both CSVs rebuilt byte-for-byte in an ignored directory. No runtime generation quality was measured. The [dataset source](DATASET_SOURCE.md) documents attribution and curation.

All 22 intended project files are visible to Git. The environment, caches, checkpoints and temporary source files are ignored. The scoped privacy screen checked all 22 intended files and nine saved notebook outputs for common credential, identifying-data, personal-path and embedded-media patterns, with zero flagged matches. These portability checks reused the installed environment. AT-21 still requires clean-environment reproduction. No product defect required a code or test change in the executed checks.

AT-01 and AT-02 retain approval for the Step 6 build with later Step 7 phone evidence. Final integrated regression remains required. AT-03 and AT-04 still need actual generation-call prevention, AT-29 needs the full keyboard flow, and AT-30 needs post-generation reset evidence. AT-20, AT-21 and AT-33 remain pending formal acceptance. Neither Jira story is formally Done. [Acceptance plan](ACCEPTANCE_TESTS.md)

## Phase 1, Step 9 — final documentation and technical review

**PASS.** The supplied Step 10A checkpoint records independent approval of Step 9. The [README](../README.md) documents the current guest and input build, repository files, setup, local and phone access, notebook execution, dataset attribution, testing and limitations. Setup requires a checkout containing the Phase 1 foundation. The [Phase 2 handover](TECHNICAL_DECISIONS.md#phase-2-handover-for-sukhchain) specifies the start conditions, input and reference contracts, proposed generation interface, held-out evaluation discipline and integrated checks.

The local regression passed all 47 tests in 6.60 seconds with zero reported failures, skips or warnings. `pip check` reported no broken requirements. The documented environment-local kernel and nbconvert command reproduced all seven notebook outputs. The temporary kernel and executed output were removed. The approved notebook, both CSVs, source files, tests and direct requirements matched their preflight hashes.

The documentation audit confirmed seven Sprint 1 stories and 24 points, with owner totals of 6, 8 and 10. The original 38-story and 142-point backlog, the remaining 31 stories and 118 points, the broader ten-story Release 1 plan and the 10-mark rubric still match. The audit covered the 22 files intended for publication at Step 9. The ignored environment, caches, temporary files and raw source downloads remain local. The scoped privacy screen covered all intended files and saved notebook outputs.

AT-01 and AT-02 remain approved on Phase 1 evidence, with 31 formal cases pending and final integrated regression still required. There are zero formally verified Done stories and zero verified completed points. Actual Jira evidence, collaborator access, formal Streamlit approval and team review remain open.

## Phase 1, Step 10A — publication and pull request

PR #1 published the 22-file foundation from `ubaid_guestaccess_fragmentinput` for independent review. The pre-publication suite passed all 47 tests in 5.13 seconds with zero failures, skips or warnings, and `pip check` reported no broken requirements. The notebook retained all seven approved executed code cells, and both CSVs matched their approved hashes. Prior desktop regression and independently reviewed private phone evidence cover guest access and the current fragment-input workflow.

## Phase 1, Step 10B — checkout portability

The independent review of PR #1 verified the original 22-file publication and identified a checkout portability issue. [`.gitattributes`](../.gitattributes) disables Git line-ending conversion for `dataset.csv`, `tests/fixtures/evaluation_cases.csv` and `NeuroVocal.ipynb`. The [publication manifest](../README.md#repository-structure) now contains 23 files. Final independent verification of the correction is pending.

| Remaining checkpoint | Status |
| --- | --- |
| Independent verification of the Step 10B correction in PR #1 | PENDING |
| Merge authorization and verification on `main` | PENDING |
| Collaborator access confirmation | PENDING |
| Actual handover to Sukhchain | PENDING |

## Open confirmations at Phase 1 handover

| Item | Status | Owner and next evidence |
| --- | --- | --- |
| Actual sprint dates, Jira statuses and burndown | BLOCKED for the available Jira connection | The read-only connector lacks access to the site. Arya verifies against official board 34 and provides genuine evidence. Planned dates remain December 12–16, 2026 in America/Toronto. |
| Collaborator access | PENDING | Repository owner verifies teammates' permissions and invitation acceptance before handover. This item is non-blocking for local Phase 1 development. |
| Streamlit substitution | PENDING | Koushik and team confirm formal approval. The team verifies actual phone use. |
| Developer contracts and curated dataset | PENDING | Ubaid, Sukhchain and Nami review integration boundaries, the implemented loader schema, curation and held-out coverage before Phase 2. |
| Academic deadline, group number, professor templates and proposed speakers | PENDING | Team confirms from the original course materials and presentation plan. |
| Sprint Review, Retrospective and contribution evidence | PENDING | Arya facilitates, Ved and Koushik collect evidence, and the team records actual feedback, backlog changes and individual work. |

## Future handover records

Complete each record at handover with the verified repository and branch, author, reviewed commit and updated `main`, clean or explained working tree and actual diff, relevant test results and evidence, reproducibility instructions, review and authorized merge references, outstanding acceptance cases, and reviewer decision.

| From → to | Expected handover | Verified date, commit, reviewer and evidence | Status |
| --- | --- | --- | --- |
| Ubaid → Sukhchain | Reviewed foundation, dataset and held-out cases, notebook, guest and input behavior, and confirmed integration contract. | Phase 1 merged at `970e405e4229896aa14f82e850ef122690b6addd`. | Foundation received |
| Sukhchain → Nami | Reviewed engine and UI/notebook generation, meaning and error evidence, and measured response times. | See below. Ubaid’s review and merge remain pending. | Prepared |
| Nami → whole team | Reviewed complete app and notebook, speech and approval evidence, and outstanding independent acceptance checks. | — | PENDING |

## Phase 2 handover to Nami

Sukhchain Singh (`shainaulakh`) prepared NVFINAL-3 / NV-02 on [NeuroVocal](https://github.com/UbaidUllah777/NeuroVocal), branch `sukh_sentence_generation`. The engine freeze is `628312d0b37b953c1499c2d733f207587d406d10`. The Phase 2 completion commit and PR URL are pending Checkpoint 10.

**Start after Ubaid independently reviews and merges Phase 2.** Verify the approved merge on `main`, synchronize your existing `nnamdi_text_to_speech` branch with that main revision and record its hash. Avoid taking the unfinished development branch directly. Follow the [setup and regression instructions](../README.md#setup) and check the examples below before extending the app.

### Reading the current result

```python
def generate_suggestions(
    fragments: str,
    dataset: Sequence[DatasetEntry]
) -> SuggestionResult:
    ...
```

Keep this interface in [suggestion_engine.py](../src/suggestion_engine.py). The result has `status`, a list of `suggestions`, an optional `message` and engine-only `elapsed_ms`. Only `success` supplies two or three distinct sentences and no message. The other statuses (`ambiguous`, `unsupported`, `error`) supply guidance and no options.

In [app.py](../app.py), follow the state through one rerun.

1. `message_fragments` holds the raw text area value. Its change callback `discard_result()` removes the session's `generation` entry. The `clear_fragments` button calls `clear_message()` to empty the widget and discard the result.
2. The `generate_suggestions` button explicitly starts a request. Clear takes priority. The app removes old results before processing, even when input repeats. Ordinary reruns reuse the current result.
3. `process_message(raw)` validates first. Invalid input returns an application-only `("validation", feedback)` without loading or generating. Under the spinner, a valid request loads the reference CSV and calls the engine with normalized text.
4. `valid_result()` checks type, finite nonnegative timing, option count, format, distinctness and guidance. It rejects an entire malformed batch. Exceptions, malformed results and engine errors yield generic recovery text without diagnostics.
5. `generation` stores `(raw_text, ("success", *options))` or `(raw_text, (status, guidance))`. Compare the raw value with current input before use. Mismatch discards the batch. Successful alternatives currently appear as read-only `st.text`. Clarification and unsupported messages are warnings. Validation and failure use errors.

### Phase 3 work still required

- Offer selection only for a current success. Highlight one selected sentence and copy it into an editable field. Preserve user edits across unrelated reruns.
- Advance the message revision and revoke approval on selection, edit, fragment change, regeneration or Clear. Reset selection and editor as well on fragment change, regeneration (even repeated output or failure) and Clear. Handle pending widget edits before acting on an old result.
- Confirm only nonblank text. Save the exact unmodified text and revision. **Confirmation stays silent.** Restoring an earlier string after editing still requires new approval.
- Provide a separate Speak action. Immediately before playback independently check the active revision, current nonblank text and exact approval snapshot. Refuse stale or mismatched requests even if invoked directly. Speak only the approved snapshot on the client. Handle unavailable speech and playback failures with useful recovery guidance.
- Preserve guest entry, validation, loading, failure handling and recovery. Extend notebook Sections 14–16 and update final conclusions. Verify silent transitions, keyboard access, touch targets and audible exact text on a physical phone with Ved. Use [AT-09 through AT-18 and AT-23 through AT-29](ACCEPTANCE_TESTS.md) and repeat integrated checks before Ubaid reviews Phase 3.

### Development walkthrough

| Fictional input | Actual alternatives or guidance |
| --- | --- |
| `water hot cup` | Could I have a cup of hot water, please? / May I have a cup of hot water? |
| `close window` | Could you close the window? / Please close the window. |
| `lights not working` | The lights are not working. / The lights aren't functioning. |
| `I need help` | I need help. / I need assistance. |
| `May I have 1 more glass of water?` | Could I have 1 more glass of water, please? / May I have 1 more glass of water? |
| `when is the test?` | When is the test? / When is the test scheduled? |
| `window` | Ambiguous, zero options. Please specify the action, such as open or close. |
| `bring two blankets` | Unsupported, zero options. I couldn't create reliable suggestions. Try rewording the message. |

Today, enter `water hot cup` and generate the two genuine alternatives. **Future Phase 3 steps 3–6** are to select one, edit hot to warm, silently confirm the exact edited message and press Speak separately.

### Phase 2 evidence and limits

The corrected [notebook](../NeuroVocal.ipynb) ran 17 code cells without errors. Section 13.11 now gives the invalid AppTest median of 14.3192 ms. The earlier 14.184275 ms was the mean. All 509 tests passed in the project environment and again in a fresh Windows virtual environment with the 35-file source reconstructed outside Git. Both passed pip check. The fresh kernel ran all 17 cells via nbclient. Application Control blocked the optional nbconvert command while loading turbohtml. Ved still needs to reproduce the published checkout. The 509-test baseline includes delayed spinner, error containment and retry checks.

On Windows desktop Chrome over loopback with the app open after blank validation, Tab committed each edit and cleared stale results. Enter on Generate produced hot water, clarification, unsupported guidance and hot water again in 393, 354, 338 and 454 ms respectively. Wall-clock timing included key delivery and accessibility-tree polling to the expected result, excluding typing. Four samples gave median 373.5 ms, nearest-rank P95 and maximum 454 ms. Both sentences appeared separately. Keyboard Clear reset the field and result. Desktop zoom at 300% provided a narrow layout spot check. Phone testing remains open.

Use these as known examples only. Independent V2 failed with 0/30 supported, 0/15 preservation generation, 0/6 ambiguity, provisional 5/5 unsupported and 4/4 invalid. All 56 nonblank messages returned unsupported. Zero sentences leave semantic correctness undefined. The preliminary policy subtotal is 9/60 (15%). Ubaid authorized integration while recommending no credit for the 15 preservation rejections pending Ved's review. See [technical decisions](TECHNICAL_DECISIONS.md#evaluation-and-disposition) for the historical comparison. Product acceptance, Streamlit and beverage approvals, official Jira and Sprint Review records, integrated notebook and physical speech checks remain open.

## Phase 3 — selection, editing, confirmation and speech

Nami implemented NVFINAL-4 / NV-03, NVFINAL-5 / NV-06, NVFINAL-6 / NV-05 and NVFINAL-7 / NV-04 on `nnamdi_text_to_speech`, starting from `main` at `a1b727cb9eb502644bb8aec1849ec813a87192f6`. The work was test-driven: each behavior had a failing test before its implementation.

- [message_state.py](../src/message_state.py) holds the message state as immutable data with pure transitions: `select`, `edit`, `confirm`, `fragments_changed`, `generation_started`, `suggestions_ready`, `reset` and `is_approved`. It has no Streamlit imports.
- [text_to_speech.py](../src/text_to_speech.py) provides `request_speech`, the only path to playback. It checks approval itself and hands only the approved snapshot to playback. The browser speaks it with the Web Speech API and reports unavailable, blocked or failed speech in plain language.
- [app.py](../app.py) shows suggestions as large option buttons, an editor, Confirm and a separate Speak button. Select, Confirm and Speak apply any edit sent with the same action before acting, so a stale approval cannot be spoken.
- When an option is selected, a visually hidden status line announces it to screen readers.
- The browser picks the most natural local English voice (natural, premium or enhanced) and skips novelty voices. Cloud voices are off by default because they would send the message to Google or Microsoft.
- [NeuroVocal.ipynb](../NeuroVocal.ipynb) Sections 14–16 demonstrate the state rules, the speech gate, the browser playback script and the end-to-end journey in the real app. Sections 17–18 now give current verification and conclusions. The generation limitations are unchanged. The only change to earlier sections is the last sentence of 13.12, which now points to the Phase 3 sections.
- The interface uses a four-step layout and the bundled Atkinson Hyperlegible Next typeface ([OFL](../static/fonts/OFL.txt)), configured in [.streamlit/config.toml](../.streamlit/config.toml).

### Evidence

- macOS, Python 3.14.10 (3.13.7 was unavailable on this machine), pinned requirements, `pip check` clean. Full suite: **592 passed** (509 baseline plus 83 new). Of the 8 voice-choice tests, 7 run the browser JavaScript in Node.js and are skipped where Node is unavailable. The 43 baseline app tests that read suggestions as `st.text` now read option buttons. Their assertions are unchanged.
- New tests map to AT-09, AT-10, AT-11, AT-12, AT-14 to AT-17, AT-23 to AT-27 and the server-side parts of AT-13, AT-18 and AT-28.
- Headless Chrome on localhost at 390 px and 1280 px widths ran the journey `water hot cup`, select the first option, edit hot to warm, Confirm, Speak. Speak stayed disabled until Confirm. The browser reported speech start and completion. The option buttons measured 309 × 61 px and 309 × 89 px at 390 px.
- Headless Chrome keyboard-only run at 390 px. Tab reached the fragment box, Generate, the first option, the editor, Confirm and Speak in that order, with visible focus on each. Enter and Space completed the journey. The screen-reader status announced the selection, and the browser reported the exact edited text as spoken with the local Samantha voice. Nobody listened, so this is not audible verification.
- **Speak sometimes stayed on "Starting speech…" (fixed).** Instrumented Chrome showed the cause. The silent iOS primer was still playing when the playback script called `cancel()` followed immediately by `speak()`, and Chrome silently dropped the message. Before the fix, 9 of 15 presses got stuck. The primer now runs only on the first tap and is never cancelled. The newest request supersedes older ones and waits for a cancelled message to finish before speaking. A request that a rerun has removed or a newer request has replaced never speaks. Speech that has not started after 4 s is cancelled and reported. After the fix, real Chrome had 0 of 40 single presses stuck and 0 of 15 rapid double presses fail. [test_speech_playback.py](../tests/test_speech_playback.py) runs the real script against a Chrome-like engine ([speech_harness.mjs](../tests/js/speech_harness.mjs)).
- Notebook: fresh-kernel nbclient execution of all 58 cells, including 23 code cells, with no errors and nbformat validation passed. Earlier sections show macOS timings and Python 3.14.10 from this run.

### Still open

Audible playback on a physical phone (AT-13, including iOS Safari), simulated speech failure on a device (AT-18), physical touch targets (AT-28), Ved's manual keyboard-only run (AT-29), a Windows Run All of the notebook (AT-20), Ubaid's independent review and the merge.

### PR 3 follow-up · December 16, 2026

Reviewed against ee9adba (66602f4 before the commit author email was updated) on macOS with Python 3.14.10. The updated suite passed 635 tests, including 43 additional cases. Notebook validation passed and all 23 code cells executed sequentially in IPython. The generation engine and approved dataset are unchanged.

The Node harness runs the generated JavaScript with a simulated document, virtual clock and speech engine. It distinguishes dispatch from audible-start events. Previously, removing a request during the silent primer could leave message text queued. This version waits for the primer and cancels invalidated requests even after dispatch. Tests cover delayed confirmation, edit and restore, selection, Clear, regeneration, stale responses, voice loss and failure guidance.

A second pass on December 18 fixed four problems found while testing this update in real Chrome:

- **First Speak could fail.** The script gave the silent primer 1.5 seconds and treated a late primer as a playback failure. A cold speech engine can take longer, so the first press failed and the second worked. The message now goes ahead and the browser queues it behind the primer. An edit still cancels it.
- **Undone typo left a dead Speak button.** Typing a character and deleting it withdrew approval in the browser while the page still showed "Confirmed". The page now hides the approval, greys out Speak and asks for confirmation again.
- **Tapping the selected option again** withdrew approval in the browser although the server kept it. Both now keep it (AT-15).
- **Speak tapped before a repeat confirmation returned** spoiled the new approval. It is now ignored.

Headless Chrome on macOS, December 18, at 390 px: first press on 10 of 10 fresh pages, 10 of 10 repeat presses and 8 of 8 presses during speech were reported as spoken. The first press also worked with the primer delayed by up to 2.5 seconds. Editing during or behind the primer meant the old message never started. Clear and choosing another option stopped speech in progress. The keyboard-only journey passed. This is what the browser reported, not a listening test.

**Outstanding checks with Ved**

1. AT-13. Record phone model, OS and browser version. Use fictional input “water hot cup”, edit hot to warm and confirm. Verify silence until Speak. Listen for exactly one reading of the approved sentence. Repeat after editing and restoring the original text, with fresh confirmation.
2. AT-18. Test a device with no available local English voice and a blocked or failed playback. Check for silence, a useful explanation and successful retry after recovery.
3. AT-28. Measure option targets at the target viewport. Verify each is at least 48 × 48 CSS pixels and can be tapped accurately with the keyboard open.
4. AT-29. Complete the keyboard-only journey and record tab order, focus visibility, Enter and Space behavior. Check that changing the message prevents stale speech.

Record observed results and tester names before marking any of these checks complete. Independent Windows reproduction remains open. Nami chose the author email shown on the PR commits.
