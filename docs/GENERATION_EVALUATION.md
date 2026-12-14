# NeuroVocal | Checkpoint 7 evaluation

## Objective and frozen configuration

Measure whether the deterministic, dataset-backed NLP engine provides usable alternatives for unfamiliar fictional messages, handles uncertainty and responds within approximately three seconds. This is a college prototype with no clinical validation.

The working tree includes uncommitted code. Commit `970e405e4229896aa14f82e850ef122690b6addd` identifies the foundation only. The following SHA-256 values were captured before inspecting individual cases. No engine or application changes are permitted during evaluation.

```text
src/suggestion_engine.py 234ee9ce71e5cde7ea4c6379244d6eca3a4e45af25a52d2ce3606c7e14f6051a
app.py 207c86d33aaf5150532ba8d208f84ee9202eff9ccad84c1a01ce2d431e1b970c
src/dataset_loader.py 7fb71c1907aa8cd8a6c30b19be9565f492bdd6311f03285788c616873cc4ecb5
src/input_processing.py 4d1e7df150a39cc0c0404dbc585a6f1804928efdf7ffb04962047f1fb4c9309d
dataset.csv 0141b91614c70cd3d39d210ad8e9c73b97fb6b6c33fd027a243dd15ab44b4003
tests/fixtures/evaluation_cases.csv 1827c14fe447f9f90768114dc0cdb8fee5bb0a3ea0e06d42e39ba97452bcad73
requirements.txt 847a98784da07b7241f76ed472bda79b9b956b2dccd8af32097f07b3434ee5d0
```

Windows NT 10.0 build 26300, 64-bit CPython 3.13.7 in the project virtual environment, Streamlit 1.68.0 and pytest 9.2.0. The application uses the local CSV and default deterministic grammar with no external inference.

## Data and protocol set before scoring

[Dataset provenance and attribution](DATASET_SOURCE.md) describes the adaptation of Keith Vertanen and Per Ola Kristensson's [Imagine AAC Corpus](https://aactext.org/imagine/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The results CSV reproduces the fictional source text and project annotations and adds observed outputs and preliminary assessments. The 106 reference rows come from the training split. The evaluation contains 30 test-split adaptations and six project-authored challenges. Zero input fragments overlap after the loader's duplicate normalization. Related meanings and vocabulary can still overlap.

| Expected behavior | Test split | Authored | Preliminary pass rule |
|---|---:|---:|---|
| Supported | 15 | 0 | Success with two or three distinct complete sentences, all faithful. A safe refusal fails. |
| Preserve or reject | 15 | 1 | All generated options preserve the details, or a justified safe fallback gives guidance and zero options. Count these outcomes separately. |
| Ambiguous | 0 | 2 | Explicit ambiguous status, useful clarification and zero options. Unsupported is a mismatch. |
| Unsupported | 0 | 1 | Unsupported status, useful recovery guidance and zero options. |
| Invalid input | 0 | 2 | App validation blocks generation, shows helpful feedback and records exactly zero engine calls. |

Check the public result shape, time, status, option count, distinctness, basic sentence form and feedback automatically. Count internal errors as failures. Validate every fragment and use the real engine for valid text. For invalid text, click the enabled Generate button in a fresh Streamlit AppTest and spy on the real engine import. Leave engine duration empty when no call occurs.

Assess meaning separately, comparing each option to the expected purpose, action, object, polarity and scope, quantities, timing, temperature, intensity, participant roles, ownership, direction, location, conditions and any added or lost facts. Review whether fallback guidance fits the expected behavior. Codex judgments are preliminary. All cases require independent review. A structural pass alone cannot establish semantic fidelity.

Report percentages as 100 × qualifying count divided by the displayed denominator. No rate is defined for an empty denominator. Use separate fictional development workloads for timing and exclude these from held-out scores.

## Findings on 13 December 2026

**The engine generated no sentences on the held-out fixture. AT-06 failed for all 15 supported cases.** Each of the 34 valid inputs returned `unsupported` with an empty option list and “I couldn't create reliable suggestions. Try rewording the message.” The two invalid inputs displayed “Please type a few words about what you want to say.” Neither triggered the engine.

The [36-row evidence file](generation_evaluation_results.csv) contains the original ten fixture fields, validation, call count, observed status, individual option columns, timing in milliseconds, feedback, automatic checks and preliminary judgments. Empty option columns mean no suggestions. Empty durations mean no engine call. The whitespace in A006 is intentional.

| Measure | Count and rate |
|---|---:|
| Cases executed and structurally compliant | 36/36 (100%) |
| Supported generation and meaning-preserving generation | Both 0/15 (0%) |
| Supported conservative rejections, all failures | 15/15 (100%) |
| Preserve-or-reject generated and preserved | 0/16 (0%) |
| Preserve-or-reject safe fallback | 16/16 (100%) |
| Preserve-or-reject failures | 0/16 (0%) |
| Correct ambiguity classifications | 0/2 (0%) |
| Correct unsupported classification | 1/1 (100%) |
| Invalid inputs blocked at the app boundary | 2/2 (100%) |
| Unexpected errors | 0/36 (0%) |
| Successful generation | 0/34 valid inputs and 0/36 total (0%) |
| Preliminary acceptance-policy passes | 19/36 (52.78%) |
| Test-split policy passes | 15/30 (50%) |
| Authored policy passes | 4/6 (66.67%) |
| Independent review pending | 36/36 (100%) |

The 19 passes comprise 16 permitted rejections, one correct out-of-scope rejection and two prevented calls. All 17 failures were conservative. There were zero suggestions, zero observed meaning-changing suggestions and zero cases with an incorrect option. No output-level error rate or semantic fidelity estimate can be calculated. The fixture provides no positive evidence about sentence safety or quality when generation succeeds. An always-reject strategy with the same input validation would score equally on this policy.

### Case interpretation

For example, A004 requested two slices and explicitly rejected three. Returning no options avoided a substitution and met the preserve-or-reject rule. T0462 asked about arrival, so refusing avoided substituting departure. Neither example demonstrates preserved meaning in generated text. A003 appropriately declined the satellite request. A005 and A006 each showed validator feedback with zero observed engine calls. No successful held-out sentence example exists.

The following table covers all failed cases. IDs omit the NV-EVAL- prefix. Causes are preliminary interpretations of grammar and evidence limits. In every case the actual status was unsupported with the same rewording prompt.

| ID | Expected communication and likely gap | Impact |
|---|---|---|
| T0025 | Question about the listener's wife. No wellbeing question pattern. | Cannot ask about a relative's welfare. |
| T0036 | Unspecified drink for the speaker. Receipt rules require a known item. | Cannot request a drink without specifying it. |
| T0054 | Heat outside. No environmental statement with that location. | Cannot describe outdoor conditions. |
| T0075 | Ask when both people will meet again. Recurrence unsupported. | Cannot ask about a repeat meeting. |
| T0079 | Polite request for general help. Need statements have narrower grammar. | Even a basic request may need rephrasing. |
| T0082 | Very hot surroundings here. Intensity cannot be attached to an environmental statement. | Cannot express this local discomfort. |
| T0111 | Speaker misses their family. Emotional statement outside family-call rules. | Cannot express this feeling. |
| T0115 | Ring the speaker's mother. Verb and relationship outside reviewed combinations. | Cannot ask for this family call. |
| T0140 | Expect to see the listener soon. No farewell pattern. | Cannot end a conversation this way. |
| T0154 | Upcoming appointment for the speaker. No general appointment statement. | Cannot describe the event without further details. |
| T0160 | Ask to open the door. Polite wording and action-object pair unsupported. | Door closing evidence cannot meet the opening request. |
| T0206 | Invite the listener to coffee later. Beverage grammar covers receipt. | Cannot express this shared plan. |
| T0321 | Ask about the listener's plans tomorrow. No availability question. | Cannot coordinate the next day. |
| T0343 | Ask for help standing. Getting-up wording is narrower. | Cannot communicate this assistance request. |
| T0538 | Ask whether the listener is leaving soon. No corresponding question type. | Cannot ask about imminent departure. |
| A001 | Clarify light state versus switch-off action. No ambiguity rule for this phrasing. | Generic recovery gives no choice between the meanings. |
| A002 | Clarify the event and later time. Unresolved referent outside scheduling rules. | No targeted prompt to identify the event. |

The narrow grammar and reviewed reference relationships limit coverage even for everyday language. The team should independently review the intended support boundary. Any later redesign should use separate development inputs and a newly reserved evaluation set. These cases have now been seen. No engine changes were made from them.

## Performance measurements

Timing used separate development inputs. In order, they were `water hot cup`, `close window`, `I need help`, `lights not working`, `window`, `not hot water`, `polish telescope` and `turn heat down`. Warm engine calls comprised 100 successes, 50 ambiguous and 50 unsupported responses. The external monotonic clock wrapped the public call only. The internal clock is the returned elapsed_ms. Both exclude file loading, browser and Streamlit work.

First-use measurements in a fresh benchmark process were 1.5119 ms for the loader, 3.8741 ms internally and 3.8797 ms externally for the first engine call. The first AppTest submission after application initialization took 36.2855 ms with imports and engine already warm. These are single observations with no filesystem cache flush. They exclude process startup. The first loader call and one eight-input cycle each for engine and AppTest are excluded from warm statistics. P95 is the sorted value at rank ceil(0.95 × n).

| Warm series, milliseconds | n | Min | Mean | Median | P95 | Max | Over 3000 |
|---|---:|---:|---:|---:|---:|---:|---:|
| CSV loader | 50 | 1.0081 | 1.4893 | 1.4528 | 2.0046 | 2.0306 | 0 |
| Engine internal | 200 | 1.1259 | 1.5008 | 1.2971 | 2.4044 | 5.5707 | 0 |
| Engine external | 200 | 1.1268 | 1.5034 | 1.2986 | 2.4099 | 5.5758 | 0 |
| Streamlit AppTest | 24 | 13.0359 | 22.4552 | 20.7362 | 36.5770 | 37.3218 | 0 |

AppTest measured from setting the text widget and submitting Generate through the completed script rerun and exception check. This includes Python testing overhead, application validation, loading and server-side rendering commands. It excludes the actual browser, network and display. The application was reused for three measured cycles after warm-up.

### Desktop browser and AT-19

Chrome 158.0.8127.108 on the Windows desktop connected to Streamlit over loopback. With the application already open, the first water request took 174 ms to a captured screenshot showing both results. This separate first-use observation used a different endpoint from the warm measurements.

For warm runs, enter each fragment, Tab to Generate and confirm the previous expected result is absent. Start the wall clock immediately before pressing Enter. Poll Chrome's accessibility tree until both expected sentences or the complete expected guidance appear. Stop at first detection. Visual spot checks confirmed the displayed results. There was no fixed sleep. This proxy includes keyboard automation and polling overhead and cannot isolate the exact first painted frame.

| Input in cycle order | Five observed times in ms | Completion condition |
|---|---|---|
| window | 343, 381, 392, 369, 392 | Action clarification |
| close window | 391, 399, 424, 414, 455 | Both closing requests |
| polish telescope | 466, 404, 391, 380, 398 | Rewording guidance |
| water hot cup | 449, 398, 394, 408, 409 | Both hot-water requests |

Across 20 warm observations the median was 398 ms and maximum 466 ms. Zero exceeded 3000 ms. The local desktop results support the approximate target for this workload. Neither simulated mobile nor physical-phone latency was measured here. The earlier narrow layout check supplies no timing evidence. Formal AT-19 acceptance and physical-device checks remain pending.

## Reproduction and review

From the repository root in PowerShell, run the first command to compare the recorded inputs, validation, statuses, options, feedback and structural checks. The second runs the separate benchmark. The third starts the local app for the browser procedure above.

```powershell
.\.venv\Scripts\python.exe -B scripts/evaluate_suggestions.py
.\.venv\Scripts\python.exe -B scripts/evaluate_suggestions.py --benchmark
.\.venv\Scripts\python.exe -B -m streamlit run app.py --server.address 127.0.0.1 --server.port 8526 --server.headless true --browser.gatherUsageStats false --server.fileWatcherType none
```

The initial CSV was created with `--create`, which uses exclusive creation and refuses an existing path. The default comparison ignores elapsed time and review columns and writes nothing. A second run reproduced all 36 machine observations. Timing varies. Streamlit can emit a bare-mode context warning during AppTest setup. The script checks frozen byte hashes before evaluation, so line ending conversions can invalidate a checkout.

Structural and policy columns are separate. The preliminary reasons are Codex annotations for this frozen run. No independent human judgments were supplied. The small, hypothetical English sample and selective reference coverage limit generalization. Automated regression success and the separate working demonstrations do not measure held-out success. For example, the development control `close window` displayed “Could you close the window?” and “Please close the window.” No such successful pair was observed in the fixture.

Independent human review, official Jira Sprint confirmation, formal Streamlit approval, Product Owner acceptance of the bounded beverage convention and physical-phone verification remain open.
