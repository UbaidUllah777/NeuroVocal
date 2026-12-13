# NeuroVocal project requirements

## Assignment

Conestoga College, SENG8100 — Agile Software Prototyping, Portfolio 3 — Project Presentation. The detailed assignment title is **Final Project: Prototype and Presentation**, worth **10 marks**. The project follows the Scrum sequence.

Persona → Product backlog → Sprint → Working result → Sprint Review → Retrospective

The professor requires a small working prototype that takes input and produces a result. Machine learning, a production application, authentication and hosting are optional. The team committed to all seven Sprint 1 stories. The rubric below comes from the supplied planning brief, which reports extraction from the original assignment documents. Original professor templates will be used in Phase 4.

## Grading rubric

| Section | Criterion | Marks | Evidence required |
| --- | --- | ---: | --- |
| A. Project discussion | A1. Problem and MVP | 1 | Clear persona and user problem. Explain the MVP. Show the original story map, explain the MVP line and why those stories were selected. |
| A. Project discussion | A2. Working prototype | 2 | Working demonstration, reproducible GitHub repository, README instructions, dataset source, input and result, at least one completed user story, and a notebook that runs from beginning to end. |
| A. Project discussion | A3. Sprint Review and Retrospective | 1 | Genuine feedback, a genuine backlog change resulting from that feedback, and at least one Start, one Stop and one Continue item. |
| A. Project discussion | A4. Scrum Summary | 1 | All five required sections and an accurate individual contribution table. |
| B. Sprint board walkthrough | B1. Sprint setup | 1 | Sprint goal, start date and end date. |
| B. Sprint board walkthrough | B2. Stories and points | 1 | Sprint stories visible with correct story points. |
| B. Sprint board walkthrough | B3. Progress | 1 | Genuinely completed stories moved to Done and an actual Jira burndown chart. |
| C. Presentation | C1. Planned presentation | 1 | Professor's six sections, approximately 10 minutes, maximum 12 minutes, with an actual working prototype and Jira board walkthrough. |
| C. Presentation | C2. Whole-team participation | 1 | All six members speak and explain their actual contributions. |

**Total 10 marks.** Project discussion 5, sprint board walkthrough 3, presentation 2.

## Product vision and personas

NeuroVocal is an accessible communication platform prototype for an academic demonstration. Clinical validation, medical diagnosis and treatment are outside its scope.

**Daniel Carter** is 58, a former accountant with aphasia and medium technology comfort. Daniel knows what he wants to say and sometimes struggles to form complete sentences. He wants to communicate everyday needs, join conversations, type less and stay in control of what he says.

> I know what I want to say. I just need some help putting the words together.

**Sarah** wants her father to explicitly approve a sentence before anything is spoken. **AI suggests. The user decides.**

## Original story map and Sprint 1 MVP

E1 Get started → E2 Enter a message → E3 Set the context → E4 Get options → E5 Choose and edit → E6 Speak aloud → E7 Reuse phrases → E8 Test and improve.

The broader roadmap contains UC1 — Express a Message, UC2 — Live Conversation Captions, and UC3 — Simplify Complex Messages. The original backlog has 38 stories and 142 points.

| Scope | Original story IDs |
| --- | --- |
| Original broader Release 1 plan | NV-07, NV-01, NV-08, NV-02, NV-09, NV-03, NV-06, NV-05, NV-04, NV-10 |
| Actual Sprint 1 | NV-07, NV-01, NV-02, NV-03, NV-06, NV-05, NV-04 |

The Sprint 1 MVP line selects seven UC1 stories worth 24 points, leaving 31 stories and 118 points in the future backlog. NV-08, NV-09 and NV-10 are outside Sprint 1. The selected stories form one usable journey with explicit approval and reliable user control. Meaning-preservation testing remains part of NV-02 acceptance. Context-setting controls, phrase reuse, UC2 and UC3 stay on the broader roadmap.

1. Open NeuroVocal in a phone or computer browser as a guest.
2. Type fragments into one large text box.
3. Generate two or three meaningful sentence options.
4. Select one option.
5. Edit the selected sentence if needed.
6. Explicitly confirm the exact final text.
7. Press Speak in a separate action to hear the approved text.

An illustrative input is `water hot cup`. The prototype could offer these options.

- I would like a cup of hot water.
- Can I have a cup of hot water?
- Please bring me a cup of hot water.

Daniel may edit `hot` to `warm` and confirm “I would like a cup of warm water.” The prototype must speak that exact approved sentence only after Daniel presses Speak. This example is a target scenario awaiting implementation and verification.

## Original stories and acceptance criteria

Allocation, points, targets and original dependencies are in the [team plan](../TEAM_PLAN.md#sprint-1--express-a-message). Verification scenarios are in the [acceptance test plan](ACCEPTANCE_TESTS.md).

### NV-07 / NVFINAL-1 — Start on my phone, no account

As Daniel, I want to open NeuroVocal in my phone's browser and start right away without creating an account, so that I can communicate the moment I need to.

Open the app URL on an actual phone and verify that the input screen loads without authentication. The original implementation note proposed mobile-first responsive React. Streamlit is the selected alternative. The phone-browser requirement applies and formal Product Owner/team approval of the substitution is pending.

### NV-01 / NVFINAL-2 — Type fragments into one big box

As Daniel, I want to type a few key words like "water hot cup" into one large text box, so that I don't have to type a full sentence.

Provide a large, readable, labelled input. Verify typing on an actual phone and keyboard usability. Blank and whitespace-only inputs must prevent generation and give helpful validation. Provide clear/reset functionality.

### NV-02 / NVFINAL-3 — Generate 2–3 complete options

As Daniel, I want 2–3 sentence options from my typed fragments, so that I can choose wording that expresses my intended message.

New supported fictional fragments must produce two or three distinct, complete, meaningful options using the actual dataset. Verify meaning preservation, loading and failure states. Measure real response times against the early target of approximately three seconds. Use held-out variations so evidence extends beyond fixed demo examples.

### NV-03 / NVFINAL-4 — Tap the sentence that matches

As Daniel, I want to select one of the suggestions with a single tap, so that choosing is fast and easy.

Select in one action, visibly highlight the option and populate the editor. Selecting a different option clears existing approval. Each selection touch target measures at least 48 CSS pixels in width and height.

### NV-06 / NVFINAL-5 — Edit a suggestion before confirming

As Daniel, I want to edit the chosen sentence before confirming it, so that the final message says exactly what I mean.

Allow edits such as changing `hot` to `warm`. Preserve the user's edit, invalidate any previous approval and require a new explicit confirmation.

### NV-05 / NVFINAL-6 — Nothing spoken until confirmed

As Sarah, I want nothing to be spoken until my father confirms the sentence, so that the AI never speaks for him.

Keep Speak unavailable before confirmation. Approval applies to the exact current text. Empty and whitespace-only final text cannot be confirmed. Editing, changing fragments, selecting a different option, clearing/resetting or regenerating invalidates approval. The speech execution path independently verifies current approval. Confirmation alone must remain silent.

### NV-04 / NVFINAL-7 — One big Speak button

As Daniel, I want one large Speak button that reads my confirmed sentence aloud, so that the listener hears my message clearly.

Show a large Speak button that becomes available only with valid approval. Verify actual audible speech on the intended device, including a mobile browser, and compare it with the exact confirmed text. Show a helpful error when speech is unavailable or fails.

## Presentation and submission

Submit `GroupN Slides.pdf`, `GroupN Board.pdf` and `GroupN Scrum Summary.pdf`. Substitute the confirmed group number for `N`. Use the professor's original templates in Phase 4. The academic deadline and group number are pending confirmation.

- The technical submission includes the public GitHub repository, working Streamlit app, executed `NeuroVocal.ipynb`, `dataset.csv`, actual dataset source and preparation documentation, necessary source and test files, `README.md` and `requirements.txt`.
- The Board PDF has a cover plus four screenshot pages showing the product backlog, sprint name/goal/dates, sprint board with stories/points/actual progress, and genuine Jira burndown.
- The Scrum Summary PDF covers the sprint goal, sprint backlog, Sprint Review, Retrospective and individual contributions. Record actual work and evidence, including genuine feedback and the resulting backlog change.
- Supporting evidence includes the official Jira link where accessible, actual Jira screenshots and burndown, recorded presentation link and genuine team contribution records.

Plan approximately 8–12 slides and 10 minutes, with a maximum of 12 minutes. All six members speak and explain their actual contribution. Walk through the real Jira board and demonstrate the working prototype. The proposed speaker allocation awaits team confirmation.

| Order | Section | Proposed speaker |
| ---: | --- | --- |
| 1 | Problem and persona | Koushik |
| 2 | Story map and MVP | Ubaid |
| 3 | Sprint walkthrough | Arya |
| 4 | Live prototype | Sukhchain |
| 5 | Sprint Review and Retrospective | Ved |
| 6 | Next sprint | Nami |
