# NeuroVocal — Accessible Communication Platform

**Conestoga College · SENG8100 — Agile Software Prototyping**

Portfolio 3 — Final Project: Prototype and Presentation

**AI suggests. The user decides.**

NeuroVocal turns some short English fragments into sentence options. Guests type a few words, tap the closest sentence, edit it, confirm the exact wording and then press a separate Speak button. The browser on the guest's own device speaks only the confirmed text.

## Problem and persona

Daniel Carter is a fictional 58-year-old former accountant with aphasia. He knows what he wants to say and can have difficulty forming a complete sentence. NeuroVocal aims to reduce the amount he needs to type while leaving him in control of the message. This is an academic prototype. Clinical validation, medical device use and treatment are outside its scope.

## Scope and implementation status

**UC1 — Express a Message.** The integrated flow is Open → Enter fragments → Generate → Select → Edit → Confirm → Speak.

| Jira issue | Original ID | Functionality | Points | Owner | Implementation status |
| --- | --- | --- | ---: | --- | --- |
| NVFINAL-1 | NV-07 | Guest access | 3 | Ubaid | Implemented and phone-tested within Phase 1 |
| NVFINAL-2 | NV-01 | Fragment input | 3 | Ubaid | Implemented and phone-tested within Phase 1. Blank input blocked before generation. |
| NVFINAL-3 | NV-02 | Sentence generation | 8 | Sukhchain | Bounded generation implemented. Held-out quality failed. |
| NVFINAL-4 | NV-03 | Sentence selection | 2 | Nnamdi | Merged into `main`. Automated tests pass. Phone and audio checks with Ved pending. |
| NVFINAL-5 | NV-06 | Sentence editing | 3 | Nnamdi | Merged into `main`. Automated tests pass. Phone and audio checks with Ved pending. |
| NVFINAL-6 | NV-05 | Explicit confirmation | 2 | Nnamdi | Merged into `main`. Automated tests pass. Phone and audio checks with Ved pending. |
| NVFINAL-7 | NV-04 | Approved speech | 3 | Nnamdi | Merged into `main`. Automated tests pass. Phone and audio checks with Ved pending. |

Jira recorded all seven Sprint 1 stories (24 points) as Done. The independent evaluation exposed a generation limitation, and the physical-device acceptance checks remain separate. The [project requirements](docs/PROJECT_REQUIREMENTS.md) cover the rubric, scope and original acceptance criteria.

## Team and responsibilities

| Team member | Role |
| --- | --- |
| Ubaid Ullah | Developer and technical lead |
| Sukhchain Singh | Sentence suggestion engine developer |
| Nnamdi Ikengah | Communication interaction and speech developer |
| Arya Patel | Scrum Master |
| Koushik Balne | Product Owner |
| Ved Vishal Patel | Product Owner support and QA coordinator |

The [team plan](TEAM_PLAN.md) records allocations and the [handover log](docs/HANDOVER_LOG.md) records verified implementation and review evidence.

## Technology stack

Python 3.13.7, Streamlit, Jupyter Notebook with ipykernel and nbconvert, CSV, pytest, Git and GitHub. The four direct dependencies are pinned in [requirements.txt](requirements.txt).

## Repository structure

- [app.py](app.py) provides the guest screen. [src](src) contains validation, loading, evidence, grammar and generation modules.
- [NeuroVocal.ipynb](NeuroVocal.ipynb) and [dataset.csv](dataset.csv) support the walkthrough.
- [tests](tests) contains regression checks and the historical fixture. [scripts](scripts) contains dataset preparation and the historical V1 evaluator.
- [docs](docs) records requirements, provenance, decisions, evidence and handover. The [V1 report](docs/GENERATION_EVALUATION.md) describes the earlier engine only.

## Setup

Clone the public repository and stay on `main`. The Streamlit app provides live audio. The notebook demonstrates the same workflow with simulated playback.

```bash
git clone https://github.com/UbaidUllah777/NeuroVocal.git
cd NeuroVocal
```

From that checkout, use **Python 3.13.7 on Windows**, the tested environment.

```bash
python --version
python -m venv .venv
```

Activate the environment in Windows Git Bash or UCRT64.

```bash
source .venv/Scripts/activate
```

On Windows PowerShell, the activation command is:

```powershell
.\.venv\Scripts\Activate.ps1
```

On macOS or Linux, the equivalent activation command is shown below. The integrated suite also passed on Linux with Python 3.13.5.

```bash
source .venv/bin/activate
```

Install the pinned direct dependencies and check their consistency.

```bash
python -m pip install -r requirements.txt
python -m pip check
```

The direct pins leave transitive versions open. Use a fresh environment to check a new installation.

## Run the integrated app

From the repository root with the virtual environment active, run

```powershell
python -m streamlit run app.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
```

Open `http://127.0.0.1:8501` without signing in. Use fictional examples.

1. Enter `water hot cup` and press **Generate suggestions**. Expect two requests for a cup of hot water. Try `close window` or `lights not working`.
2. Select **Could I have a cup of hot water, please?** Change **hot** to **warm** in the final message.
3. Press **Confirm message**. The app stays silent. Verify the wording, then press **Speak** once. With a local English voice, listen for “Could I have a cup of warm water, please?”
4. Edit the message. Confirm again before speaking, even if you undo the edit. **Clear** removes the draft and suggestions.
5. Try a blank input for validation or `window` for a clarification prompt.

Every valid explicit request loads `dataset.csv`. Reviewed row content enables grammatical patterns. The engine checks candidate sentences against the interpreted meaning and returns two or three alternatives when supported. Unfamiliar combinations often fail.

### Better speaking voices

NeuroVocal speaks with the most natural English voice on the device, preferring natural, premium or enhanced voices and skipping novelty voices. The status line after Speak names the voice used. For a more realistic voice, download one once.

- **iPhone or iPad:** Settings → Accessibility → Spoken Content → Voices → English, then download a voice marked Premium or Enhanced, such as Ava or Zoe.
- **Mac:** System Settings → Accessibility → Spoken Content → System voice → Manage Voices, then download a Premium voice.
- **Android:** install or update Speech Services by Google and download a high-quality English voice.

Cloud voices, such as Chrome's Google voices and Edge's Online (Natural) voices, send the message text to Google or Microsoft. The app requires an explicitly local English voice. If none is available, it asks you to install one and stops before dispatch. Changes to the editor, input, selection or generation invalidate pending speech, even when you restore the original wording. Confirm again and press Speak. `client_speech_html(..., allow_network_voices=True)` enables them only after team approval.

### Mobile testing

Use fictional inputs and connect the computer and phone to the same trusted network. Replace `YOUR_PRIVATE_IP` with the computer's active private IPv4 address.

```bash
python -m streamlit run app.py --server.address=YOUR_PRIVATE_IP --server.port=8501 --server.headless=true --browser.gatherUsageStats=false
```

Open `http://YOUR_PRIVATE_IP:8501` in the phone browser. This academic prototype is intended for trusted local-network use. Public hosting and production security are outside its scope.

## Run the notebook

1. Open the repository root in VS Code.
2. Open [NeuroVocal.ipynb](NeuroVocal.ipynb).
3. Select the Python kernel from this project's `.venv`.
4. Restart the kernel.
5. Select **Run All**.

For a command-line run from the root, activate the project environment and register its kernel. This PowerShell example writes an executed copy outside the checkout. Choose an unused output name.

```powershell
python -m ipykernel install --sys-prefix --name neurovocal --display-name "Python (NeuroVocal .venv)"
python -B -c "import nbformat as nf; from nbclient import NotebookClient; n=nf.read('NeuroVocal.ipynb',4); NotebookClient(n,kernel_name='neurovocal',timeout=90).execute(); nf.validate(n); nf.write(n,'../NeuroVocal.executed.ipynb')"
```

The fresh Windows installation ran the notebook through nbclient, installed with the pinned tooling. On the test machine Windows Application Control blocked a turbohtml DLL during optional nbconvert startup. Leave device policy in place.

The integrated notebook has 58 cells, including 23 code cells. Section 13 uses the production engine and reports historical results without running private evaluations. Sections 14–16 demonstrate selection, editing, confirmation, the speech gate and the end-to-end journey in the real app. All 23 code cells ran without errors in a fresh kernel on macOS with Python 3.14.10. A Windows Run All on the tested environment remains to be repeated. [IPython kernel setup](https://ipython.readthedocs.io/en/stable/install/kernel_install.html) · [nbconvert usage](https://nbconvert.readthedocs.io/en/latest/usage.html)

## Dataset and attribution

**A Crowdsourced Corpus of AAC-like Communications**, also known as Imagine AAC Corpus, is by **Keith Vertanen and Per Ola Kristensson**. Their paper, *The Imagination of Crowds: Conversational AAC Language Modeling using Crowdsourcing and Large Data Sources*, appeared in EMNLP 2011, pages 700–711. The selected corpus material and its documented adaptation carry CC BY 4.0 attribution. That notice applies to the dataset material. [Official corpus](https://aactext.org/imagine/) · [Publication](https://aclanthology.org/D11-1065/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Humans wrote the original communications for hypothetical AAC scenarios. The source does not contain clinical aphasia speech. NeuroVocal preserves original wording in 106 selected reference records, with Codex-assisted derived fragments and annotations. The 36 separate evaluation cases include 30 held-out source records and six project-authored artificial probes. The adapted data is small and English-only. See [dataset provenance and reproduction](docs/DATASET_SOURCE.md) for the original counts, source checksums, schema, selection and limitations.

## Automated tests and acceptance

Install Node.js for the JavaScript playback tests. Run `python -m pytest -ra` in the activated environment.

```powershell
.\.venv\Scripts\python.exe -B -m pytest -ra -p no:cacheprovider
```

The merged app at `5854cce` passed all 635 tests on Linux with Python 3.13.5. Chromium checks with simulated voices verified the edited message, local-only fallback, and cancellation after editing or clearing. These checks do not establish audible playback.

The 635 regression tests check implemented behavior, including 126 Phase 3 tests for selection, editing, confirmation, screen-reader announcement, the speech gate, voice choice and browser playback reliability. The engine generated options for 77 of 106 development fragments. In independent V2 testing it generated **zero suggestions**, including 0/30 supported successes. All 56 nonblank inputs returned unsupported. The app blocked four invalid inputs. The original acceptance criteria still apply.

See the [acceptance matrix](docs/ACCEPTANCE_TESTS.md) and [Phase 3 handover](docs/HANDOVER_LOG.md#phase-2-handover-to-nami). Physical-device regression, integrated speech, accessibility review and Product Owner acceptance remain open.
