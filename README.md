# NeuroVocal — Accessible Communication Platform

**Conestoga College · SENG8100 — Agile Software Prototyping**

Portfolio 3 — Final Project: Prototype and Presentation

**AI suggests. The user decides.**

NeuroVocal is designed to turn fragmented words into sentence options. The user selects and edits an option, confirms the exact text, and chooses when to speak the approved message. The current Phase 1 build provides guest access, a labelled input field, validation and Clear.

## Problem and persona

Daniel Carter is a fictional 58-year-old former accountant with aphasia. He knows what he wants to say and can have difficulty forming a complete sentence. NeuroVocal aims to reduce the amount he needs to type while leaving him in control of the message. This is an academic prototype. Clinical validation, medical device use and treatment are outside its scope.

## Scope and implementation status

**UC1 — Express a Message.** The planned flow is Open → Enter fragments → Generate → Select → Edit → Confirm → Speak.

| Jira issue | Original ID | Functionality | Points | Owner | Implementation status |
| --- | --- | --- | ---: | --- | --- |
| NVFINAL-1 | NV-07 | Guest access | 3 | Ubaid | Implemented and phone-tested within Phase 1 |
| NVFINAL-2 | NV-01 | Fragment input | 3 | Ubaid | Implemented and phone-tested within Phase 1. Generation-boundary checks pending. |
| NVFINAL-3 | NV-02 | Sentence generation | 8 | Sukhchain | Pending Phase 2 |
| NVFINAL-4 | NV-03 | Sentence selection | 2 | Nami | Pending Phase 3 |
| NVFINAL-5 | NV-06 | Sentence editing | 3 | Nami | Pending Phase 3 |
| NVFINAL-6 | NV-05 | Explicit confirmation | 2 | Nami | Pending Phase 3 |
| NVFINAL-7 | NV-04 | Approved speech | 3 | Nami | Pending Phase 3 |

Sprint 1 covers seven stories and 24 points. Formal completion remains unverified for all stories and points. NVFINAL-2 still requires evidence that blank and whitespace-only input stops the actual generation call. The [project requirements](docs/PROJECT_REQUIREMENTS.md) cover the rubric, scope and original acceptance criteria.

## Team and responsibilities

| Team member | Role |
| --- | --- |
| Ubaid Ullah | Developer and technical lead |
| Sukhchain Singh | Sentence suggestion engine developer |
| Nami | Communication interaction and speech developer |
| Arya Patel | Scrum Master |
| Koushik Balne | Product Owner |
| Ved Vishal Patel | Product Owner support and QA coordinator |

The roles describe planned responsibilities. The [team plan](TEAM_PLAN.md) records allocations and the [handover log](docs/HANDOVER_LOG.md) records verified implementation and review evidence.

## Technology stack

Python 3.13.7, Streamlit, Jupyter Notebook with ipykernel and nbconvert, CSV, pytest, Git and GitHub. The four direct dependencies are pinned in [requirements.txt](requirements.txt).

## Repository structure

```text
NeuroVocal/
├── .gitattributes
├── .gitignore
├── README.md
├── TEAM_PLAN.md
├── app.py
├── NeuroVocal.ipynb
├── dataset.csv
├── requirements.txt
├── docs/
│   ├── ACCEPTANCE_TESTS.md
│   ├── DATASET_SOURCE.md
│   ├── HANDOVER_LOG.md
│   ├── PROJECT_REQUIREMENTS.md
│   └── TECHNICAL_DECISIONS.md
├── scripts/
│   ├── dataset_curation.tsv
│   └── prepare_dataset.py
├── src/
│   ├── __init__.py
│   ├── dataset_loader.py
│   └── input_processing.py
└── tests/
    ├── fixtures/
    │   └── evaluation_cases.csv
    ├── test_app_guest.py
    ├── test_app_input.py
    ├── test_dataset.py
    └── test_input.py
```

The publication manifest contains 23 files. [`.gitattributes`](.gitattributes) preserves the verified bytes of both CSVs and the notebook during Git checkout.

## Setup

Clone the repository and check out a branch or commit that contains the Phase 1 foundation before running the setup commands. After the authorized Phase 1 merge, `main` will contain the reviewed implementation described below.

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

On macOS or Linux, the equivalent activation command is shown below. Those platforms and other Python versions remain unverified.

```bash
source .venv/bin/activate
```

Install the pinned direct dependencies and check their consistency.

```bash
python -m pip install -r requirements.txt
python -m pip check
```

The direct pins support reproducibility. Final clean-environment installation and reproduction remain pending.

## Run the Phase 1 app

From the repository root with `.venv` activated, run:

```bash
python -m streamlit run app.py --server.address=127.0.0.1 --browser.gatherUsageStats=false
```

Open `http://localhost:8501`. The app opens directly to the communication screen without login.

1. Enter a fictional example such as `Need water`, `Water hot cup`, `No visitors` or `Want 2 cups`.
2. Select **Check message** and read the validation feedback. An empty or whitespace-only message asks you to enter a few words.
3. Select **Clear** and confirm that the input and feedback reset.

**Generate suggestions** stays disabled until Phase 2. The current check validates input, and the reference records are examples from the dataset.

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

For a command-line run from the repository root in Git Bash, activate `.venv`, register the kernel inside it and save the executed copy to an ignored directory.

```bash
python -m ipykernel install --sys-prefix --name neurovocal --display-name "Python (NeuroVocal .venv)"
mkdir -p tmp/notebook
python -m nbconvert --to notebook --execute --ExecutePreprocessor.kernel_name=neurovocal \
  --ExecutePreprocessor.timeout=60 --output-dir=tmp/notebook \
  --output=NeuroVocal.executed.ipynb NeuroVocal.ipynb
```

The current notebook has 25 cells, including seven executable code cells. It loads 106 references in seven categories and passes seven structural data checks. Phases 2 and 3 will extend this same notebook. Final integrated notebook acceptance remains pending. [IPython kernel setup](https://ipython.readthedocs.io/en/stable/install/kernel_install.html) · [nbconvert usage](https://nbconvert.readthedocs.io/en/latest/usage.html)

## Dataset and attribution

**A Crowdsourced Corpus of AAC-like Communications**, also known as Imagine AAC Corpus, is by **Keith Vertanen and Per Ola Kristensson**. Their paper, *The Imagination of Crowds: Conversational AAC Language Modeling using Crowdsourcing and Large Data Sources*, appeared in EMNLP 2011, pages 700–711. The selected corpus material and its documented adaptation carry CC BY 4.0 attribution. That notice applies to the dataset material. [Official corpus](https://aactext.org/imagine/) · [Publication](https://aclanthology.org/D11-1065/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Humans wrote the original communications for hypothetical AAC scenarios. The source does not contain clinical aphasia speech. NeuroVocal preserves original wording in 106 selected reference records, with Codex-assisted derived fragments and annotations. The 36 separate evaluation cases include 30 held-out source records and six project-authored artificial probes. The adapted data is small and English-only. See [dataset provenance and reproduction](docs/DATASET_SOURCE.md) for the original counts, source checksums, schema, selection and limitations.

## Automated tests and acceptance

```bash
python -m pytest -q
```

The local baseline is **47 passing tests** across 18 dataset, three guest-access, 17 input-validation and nine application integration cases. The [acceptance plan](docs/ACCEPTANCE_TESTS.md) tracks separate product evidence. AT-01 and AT-02 are approved on Phase 1 evidence and require regression on the final integrated build. The other 31 scenarios remain pending.

## Current limitations and handover

- Generation, selection, editing, explicit confirmation and client-device speech remain pending. Generation quality and response time have yet to be measured.
- The planned `water hot cup` scenario still needs meaningful engine coverage. Its exact input and example sentences were absent from the original corpus downloads.
- Complete accessibility compliance and clinical effectiveness have yet to be established. Use fictional inputs for academic demonstrations.
- Final integrated regression and clean-environment reproduction remain pending. Phase 2 starts after review and an authorized merge into `main`. See the [Phase 2 handover](docs/TECHNICAL_DECISIONS.md#phase-2-handover-for-sukhchain).
