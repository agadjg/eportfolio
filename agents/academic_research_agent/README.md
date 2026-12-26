# Academic Research Agent - Individual Project - Intelligent Agent Module October 2026
- The architecture and setup are based on the proposed design report (*Academic Research Assistant - System Design Proposal Report - Group B*) 
- Individual version built on the Group B proposal (`individual-agent-agnieszka`) 
- The group version is preserved at the Git tag `group-baseline`

* * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * * *

## 1. Project Purpose and Overview
The academic research agent supports early-stage literature discovery. It takes a research question and generates a structured report based on the publication abstracts it finds. This report is intended to guide, not replace, critical reading and independent evaluation. Researchers should validate the agent’s assumptions and check its sources for potential retrieval bias (Weidinger *et al.*, 2021). Users remain responsible for their conclusions and should observe applicable licensing restrictions and source-reuse requirements (ACM, 2018; Amershi *et al.*, 2019). 

## 2. Agent Architecture
The academic research agent has a modular, single-agent design, organised around five functions:

- **Decompose the question**: inspired by the Plan-and-Solve approach (Wang *et al*., 2023), the planner breaks the research question into subquestions before any search.
- **Refine the queries using screening gaps**: In a ReAct-inspired observe–reason–act cycle (Yao *et al*., 2023), the agent retrieves and screens results, and then returns subquestions with fewer than two relevant publications to the planner for new queries. Unlike ReAct, a fixed rule in the controller decides when to search again, and only when `--max-iterations` is 2 or more.
- **Coordinate execution**: A Python controller manages the workflow, applies rule-based decisions and keeps a shared state across iterations within each run (Sumers *et al.*, 2024).
- **Apply LLM judgement**: LLMs handle input parsing, planning, screening and assessment. Screening and assessment use the LLM-as-a-judge approach (Zheng *et al.*, 2023).
- **Support human review**: Each completed run also writes a CSV listing every statement in the report (claims, evidence gaps, limitations, recommendations and the overall assessment), with the cited papers' IDs and abstracts and empty columns for a reviewer's score, attribution check and notes. 

## 3. How the Agent Works 
Some stages below are deterministic: Python code with no model call, so the same inputs give the same result. The language-model steps (input parser, planner, screening, assessment) can vary between runs (see **Variation** in section 8).

A run works through the following stages:
1. **Input**: The research question, including optional minimum citation count and year range, is read either by an LLM input parser or, with `--structured-input`, exactly as given.
2. **Plan**: The planner (`agent/planner.py`) splits the question into 2–4 subquestions (e.g. `subq1`, `subq2`) and writes and maps a search query for each subquestion.
3. **Search**: Each query is sent to OpenAlex (`agent/openalex_retrieval.py`). Only publications with an abstract are kept for screening and assessment. Duplicates across queries and iterations are merged (by OpenAlex ID / DOI), so a paper is screened once and keeps all subquestions it was found for.
4. **Screen**: The screening is done in batches of 4. An LLM judge (`agent/screening_judge.py`) scores each publication's relevance to the question (score 3 or higher counts as relevant). It also records key findings and, for each subquestion, what the retrieved publication does not cover. 
5. **Count Check**: The deterministic `agent/controller.py` counts relevant publications per subquestion. A subquestion with fewer than 2 relevant publications is treated as under-covered.
6. **Requery**: If some subquestions are under-covered and the iteration limit allows it, the controller sends them back to the planner, which writes new queries for those subquestions only, using their counts and the screening gaps from their relevant papers. Search and screening then repeat for the new queries. Each requery call is recorded in the revision log (gaps, previous queries, new queries, reason).
7. **Assess**: After the loop, the assessment judge (`agent/assessment_judge.py`) makes one LLM call that summarises the relevant evidence and decides whether it is sufficient.
8. **Report**: The deterministic report writer (`agent/report_write.py`) writes a text report, including a cost estimate when rates are given, and a Crossref DOI line (with `--check-dois`). The run's state is saved as JSON alongside a CSV for the final human review.

**Run Stop**: The controller stops the run when every subquestion is covered, when no new queries are produced, or when an iteration, API call or token limit is reached. The following statuses are recorded: `coverage_met`, `no_new_queries`, `iteration_limit_reached`, `budget_exhausted`, `failed`. A failed run saves a partial state and report (see section 5.6).

**Budget**: API calls and tokens are checked before every call. OpenAlex requests retry twice on timeouts, connection errors, HTTP 429 and 5xx responses.

**Simple Baseline**: The repository also contains a fixed-search baseline (`agent/baseline.py`) used for comparison. This simple agent runs fixed queries and a single synthesis step, without the planner, screening judge or assessment judge.

### 3.1. Individual Changes Implemented

- **Model setting:** one place for the model name (optional `OPENAI_MODEL`) and an optional reasoning-effort setting, with gpt-6-luna and effort "none" as the default, because gpt-4o-mini is being retired.
- **New planner prompts:** separate prompts for initial planning and requery, with a version label saved in the run state. 
- **Gap-driven requery:** pass the screening gaps for each under-covered subquestion to the requery step, and keep a revision log (gap, previous queries, new query, reason). 
- **Split stop status:** replace the single `operational_limit_reached` outcome with separate iteration-limit and budget outcomes. 
- **Per-call log and cost:** record each API call's stage and token use, and estimate cost with the same method as the baseline. 
- **Crossref DOI count:** an optional check of how many cited DOIs have a Crossref record. This is a reference check, not a judgement of source quality. 
- **Matched comparison settings:** `run_comparison.py` passes one set of cost rates to both systems, `--check-dois` to the adaptive run, and a baseline-only results limit so the baseline is not limited to 3 papers. 

## 4. Repository Layout

All paths are relative to `agents/academic_research_agent/`.

- `agent/`: The agent itself: controller, planner, OpenAlex retrieval, screening and assessment judges, report writer, shared state, API usage log, Crossref check, and the fixed-search baseline (`baseline.py`, `baseline_report.py`, `fixed_search.py`).
- `evaluation/`: comparison runner (`run_comparison.py`), baseline DOI check (`check_baseline_dois.py`), blinded paper-labelling workbook (`build_scoring_workbook.py`), planner, screening and assessment evaluators, and their data (see `evaluation/README.md`).
- `tests/`: offline tests (19 files): unit, controller integration and end-to-end; `conftest.py` blocks all network access.
- `evidence/`: kept evidence: per-step test outputs (`*_test_output.txt`), `remediation_log.md`, `requests.md` (research questions Q1–Q3), and one folder per question (`q1_games_creativity/`, `q2_language_apps/`, `q3_household_waste/`) with planner outputs, baseline, adaptive and comparison runs, DOI checks and `notes.md`. `smoke_test_gpt6luna/` holds the model-switch smoke tests. `q1_demo_run/` holds the recorded Q1 demonstration run (see its`notes.md`)
- `archive/`: the group's earlier evaluation scripts and judges, kept for reference. Not used by the agent or the comparison runner; a few tests in `tests/test_evaluation_current.py` and the `evaluation/README.md` examples still read files from it.
- `reports/`: default output folder for new runs. It is git-ignored (see 5.6).
- `.env.example`: template for `.env` (API keys and optional settings); `.env` itself is git-ignored.
- `requirements.txt`, `README.md`: Python packages, and this file.

## 5. Installation and Run

### 5.1. Requirements

- **Python** 3.12. Tested with Python 3.12.10 (Python Software Foundation, n.d.a).
- **Python packages**: listed in `requirements.txt`.
- **pytest**: for the offline tests (pytest-dev, n.d.), tested with 9.2.0. It is installed separately, as shown below.
- **API keys:** `OPENAI_API_KEY` is required for live runs; `OPENALEX_API_KEY` is optional. Both are placed in a `.env` file in `agents/academic_research_agent/`, created from `.env.example`. The `.env` file is git-ignored and never committed.
- **CROSSREF_MAILTO** (optional): a contact email sent to Crossref with `--check-dois`. It is read from the environment only and never saved.

### 5.2. Installation Steps

1. The agent run should start from the following folder: `agents/academic_research_agent/`.
2. Next, create and activate a virtual environment, install the packages and pytest, and create your `.env` file from the template:

```bash
cd agents/academic_research_agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
cp .env.example .env
```

3. Then, open `.env` and add your `OPENAI_API_KEY`.

### 5.3. Tests (offline)

Run from `agents/academic_research_agent/` with the virtual environment active:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q tests
```
Compiled .pyc files are tracked in the group repository. To avoid rewriting them, set PYTHONDONTWRITEBYTECODE=1 for the commands in this section and below, as the commands in 5.5 do.

The tests run offline: tests/conftest.py (group file, unchanged) blocks outgoing connections and DNS lookups in every test, sets a dummy OpenAI key and removes the OpenAlex key. No API calls are made and no real keys are needed. Tests that need HTTP use mocks, and a missing mock makes the test fail rather than reach the network.

Latest result (23 December 2026): 442 passed on a clean install from a fresh clone of the pushed branch (`evidence/clean_install_test_output.txt`). Earlier results are in `evidence/` (one `*_test_output.txt` file per step, starting from `baseline_test_output.txt` with 325 passed), and failures and their fixes are recorded in `evidence/remediation_log.md`.

### 5.4. Adaptive Agent

Each run makes paid OpenAI API calls and queries OpenAlex for free. The default model, gpt-6-luna, costs $0.10 per 1M input tokens and $0.50 per 1M output tokens. The earlier gpt-4o-mini runs cost $0.15 and $0.60 respectively (OpenAI, n.d.d).

The model and reasoning effort can be changed in `.env` with `OPENAI_MODEL` and `OPENAI_REASONING_EFFORT` (see `.env.example`); leave both empty to use gpt-6-luna with effort "none".

```bash
python -m agent.main
```

The agent asks for a research question, optionally with a minimum citation count and a year range. An LLM input parser extracts this information. To skip the parser and pass the question and filters exactly as written, use `--structured-input`:

```bash
python -m agent.main --structured-input --question "How does circadian rhythm relate to employees' work performance?" --min-citations 5 --year-from 2015 --year-to 2026
```

The filter flags (`--min-citations`, `--year-from`, `--year-to`) only work together with `--structured-input`.

Settings and their defaults in `agent/main.py`:

| Flag | Default |
|---|---|
| `--question` | none: the agent asks for the question interactively |
| `--structured-input` | off: the LLM input parser reads the question and filters |
| `--min-citations` | 0 (only with `--structured-input`) |
| `--year-from`, `--year-to` | no year filter (only with `--structured-input`) |
| `--max-iterations` | 1 |
| `--max-api-calls` | 20 |
| `--max-tokens` | 15000 (the comparison runs used 30000; a run with a requery can exceed 15000) |
| `--max-results-per-query` | 3 |
| `--input-usd-per-million`, `--output-usd-per-million`, `--retrieval-usd-per-call` | none: the cost estimate shows unknown parts as "unknown" |
| `--check-dois` | off |
| `--reports-dir` | `reports/` in this folder |

The agent does not requery with the default `--max-iterations 1`, setting it to 2 or more enables the requery.

### 5.5. Comparison with the Baseline Agent

```bash
PYTHONDONTWRITEBYTECODE=1 python -m evaluation.run_comparison \
  --question "How is digital game engagement associated with creative personality traits among teenagers?" \
  --year-from 2015 --year-to 2026 \
  --max-tokens 30000 \
  --max-iterations 2 \
  --baseline-max-results-per-query 12 \
  --check-dois \
  --input-usd-per-million 0.1 --output-usd-per-million 0.5 --retrieval-usd-per-call 0 \
  --output-dir reports/<new_folder>
```

This runs the adaptive agent and then the baseline with the same question, filters and limits. The limits apply to each workflow separately. The output directory must not already exist. `reports/` is ignored by git. The recorded runs are in `evidence/q1_games_creativity/` (including `repeat_runs/`), `evidence/q2_language_apps/` and `evidence/q3_household_waste/`.

For comparison runs:

- **`--max-iterations 2`** (adaptive only): With the default of 1 the requery step never runs, so the comparison would not test adaptation. A value of 2 allows the initial search plus one requery round.
- **`--structured-input`** (added automatically by `run_comparison`): It keeps the question exactly as written, so both systems get the same input. When running `agent.main` on its own for a comparison, include this flag.
- **`--baseline-max-results-per-query 12`** (baseline only): The shared `--max-results-per-query` (default 3) suits the adaptive agent, which runs several queries. The baseline runs a single query, so with the shared value it would see at most 3 papers, against the adaptive agent's 12 in the Q1 v3 run. Without the flag the baseline keeps the shared value.
- **`--input-usd-per-million`, `--output-usd-per-million`, `--retrieval-usd-per-call`**: One set of rates is used for both cost estimates, so the costs are comparable. Any rate left out shows as unknown. The rates above are the ones used for Q1–Q3.
- **`--check-dois`** (adaptive only): It counts how many cited DOIs have a Crossref record (section 5 of the report). This is a reference check only; it does not judge validity or relevance. The baseline is checked afterwards with a separate script, which reads the saved state and never edits it:

```bash
PYTHONDONTWRITEBYTECODE=1 python -m evaluation.check_baseline_dois \
  --state reports/<new_folder>/baseline/state.json \
  --output reports/<new_folder>/baseline_doi_check.json
```

The baseline can also be run on its own:

```bash
python -m agent.baseline --question "<research question>" --output-dir reports/<new_folder>
```

### 5.6. Saved Agent Output

- **Successful runs:** `research_state_<timestamp>.json` and `human_review_<timestamp>.csv` in `--reports-dir`.
- **Literature report:** `agents/academic_research_agent/reports/literature_report_<timestamp>.txt`. This location ignores `--reports-dir`.
- **Failed runs:** `failed_research_state_<timestamp>.json` and a matching `.txt` report in `--reports-dir`.
- **Comparison runs:** `comparison.json`, plus `adaptive/` and `baseline/` subfolders, inside `--output-dir`.
- Everything in `agents/academic_research_agent/reports/` is git-ignored, so keep `--reports-dir` and `--output-dir` inside it. Runs used as evidence are copied into `evidence/`, with `report.txt` (adaptive) alongside `report.md` (baseline).

## 6. Results 
This section reports the comparison runs for the three research questions (Q1–Q3 in evidence/requests.md). Each run used the following settings (see 5.5): `--max-iterations 2`, `--max-tokens 30000`, baseline 12 results per query, rates $0.10 / $0.50 per 1M input / output tokens (OpenAI, n.d.d) and $0 per retrieval call.

**Table 1. Adaptive agent, one run per request**

| Request | Stop status | Requery | Papers retrieved / relevant | Coverage |
|---|---|---|---|---|
| Q1 games and creativity | iteration limit reached | 1 | 9 / 4 | not met (subq2 had 1 paper) |
| Q2 language apps | coverage met (round 1) | none | 6 / 5 | met |
| Q3 household waste | coverage met (round 1) | none | 6 / 5 | met |

**Table 2. Adaptive agent against baseline (adaptive / baseline)**

| Request | Baseline papers (retrieved / selected) | Agent verdict: evidence sufficient | Tokens (adaptive/baseline ratio) | Estimated cost USD (adaptive/baseline ratio) | DOIs with a Crossref record (found of checked) |
|---|---|---|---|---|---|
| Q1 | 12 / 8 | no / no | 16,479 / 3,760 (4.4) | 0.0032 / 0.0006 (5.5) | 3 of 3 / 8 of 8 |
| Q2 | 12 / 8 | yes / yes | 10,934 / 3,948 (2.8) | 0.0022 / 0.0008 (2.8) | 5 of 5 / 7 of 7 |
| Q3 | 12 / 8 | no / no | 11,479 / 4,478 (2.6) | 0.0023 / 0.0008 (2.9) | 5 of 5 / 4 of 5 |

Cited papers without a DOI could not be checked:
- Q1 adaptive: 1 of 4
- Q2 baseline: 1 of 8
- Q3 baseline: 3 of 8 (and 1 of the 5 checked baseline DOIs had no Crossref record)

Results are indicative only: Q2 and Q3 are single runs, and Q1 has four runs (see Table 3).
- Only Q1 used the requery.
- Retrieval volume was close in Q1 (9 against 12 in run 1) but not matched in Q2 and Q3 (6 against 12).
- The DOI counts have different denominators: the adaptive agent's screened-relevant papers against the baseline's first 8 selected.
- Details are in each question's `notes.md`, `comparison_run/` folder and, for Q1, `repeat_runs/`.

**Table 3. Q1 repeated with identical settings (adaptive / baseline)**

| Run | Stop status | Requery | Papers retrieved / relevant | Coverage | Sufficient | Tokens | Estimated cost (USD) |
|---|---|---|---|---|---|---|---|
| 1 (comparison run) | iteration limit reached / completed | 1 (subq1, subq2) | 9 / 4 | not met (subq1 3, subq2 1) | no / no | 16,479 / 3,760 | 0.0032 / 0.0006 |
| 2 | iteration limit reached / completed | 1 (subq2) | 9 / 4 | not met (subq1 3, subq2 1) | no / no | 14,644 / 3,889 | 0.0026 / 0.0006 |
| 3 | iteration limit reached / completed | 1 (subq1, subq2) | 11 / 1 | not met (subq1 1, subq2 0) | no / no | 15,933 / 4,109 | 0.0029 / 0.0007 |
| 4 | coverage met / completed | 1 (subq2) | 8 / 3 | met (subq1 2, subq2 2) | no / no | 13,781 / 4,022 | 0.0027 / 0.0007 |

- The requery ran in all four runs but found new relevant papers only in runs 1 and 2. 
- Coverage was met once (run 4), by counting a paper already found for subq1 towards subq2. 
- The plan differed in every run, while the baseline retrieved the same 12 papers each time, although the baseline's report text differed.
- Across the runs the adaptive agent used 3.4–4.4 times the tokens and 3.8–5.5 times the estimated cost of the baseline.
- Both systems judged the retrieved evidence insufficient in every run.

### 6.1. Human review (Q1 question: games and creativity)
**Scope**: I compared the baseline with the adaptive agent on Q1 only, the one question where the requery triggered. Q2 and Q3 are reported from the run logs and were not manually scored. 

The evaluation builds on the group's design for checking the screening judge against human labels. I added a human comparison of the two systems' retrieval and a rubric for report quality, based on my pilot findings.

**Method**:
- *Retrieval*: I pooled and shuffled the 20 unique papers retrieved by the two systems (Buckley *et al.*, 2007), shown with title and abstract only, with the system key kept separately. I scored each paper on the screening judge's 1–4 relevance scale, or NA where there was no real abstract (a forum description). Scores of 3 and 4 count as relevant. Precision, recall and F1 are calculated per system. Recall only counts the 20 papers I labelled. Relevant papers that neither system found are not in this set, so the true recall might be lower (Buckley *et al.*, 2007).
- *Screening*: I compared the screening judge's scores with mine on 9 adaptive papers, using precision, recall and F1 (scores 3–4 as relevant) and mean absolute error. The check matters because LLM judges can be biased (Zheng *et al.*, 2023). The baseline has no screening step, so this check covers the adaptive agent only.
- *Report quality*: I scored both reports 0–2 on coverage, neutrality, sufficiency and query usefulness, based on findings from my pilot runs and the expected coverage in `evidence/requests.md`. The rubric has not been validated.

**Results** (Q1, comparison run 1):
Note: NA papers (3, all from the baseline) are left out of precision.

| Measure | Baseline | Adaptive |
|---|---|---|
| Precision | 0.22 | 0.56 |
| Recall | 0.33 | 0.83 |
| F1 | 0.27 | 0.67 |

Screening judge against my labels, 9 adaptive papers:
- Precision 1.00, recall 0.80, F1 0.89, MAE 0.33

| Rubric dimension (0–2) | Baseline | Adaptive |
|---|---|---|
| Coverage | 1 | 1 |
| Neutrality | 0 | 1 |
| Sufficiency | 2 | 2 |
| Query usefulness | 1 | 2 |
| Totals (of 8) | 4 | 6 |

**Limits**:
- One rater, one question, one run per system. Repeat runs vary, so the results are indicative only.
- Partly blinded: I did not see the system or model score when labelling, but I had already analysed the runs, which may have influenced my labels. The reports were scored unblinded.
- Only 20 papers, no consistency check on my labels, and recall is an upper bound. Rubric not validated.
- Not scored: planning, evidence extraction, synthesis and claim-level support.

## 7. Provenance

The provenance table captures individual changes to the group agent.

| Component | Source (group or individual) | What changed and why | Evidence |
|---|---|---|---|
| Planner prompt: shared sections (SCOPE exception for examples, NEUTRAL WORDING, VAGUE CONSTRUCTS, QUERIES, REASONING) | Individual (rules and observations coming from the initial tests) | New rules written in response to the old-prompt plans for Q1–Q3: an example given with "such as" sets the category, not the scope; neutral wording that allows negative, mixed and null findings; vague constructs mapped to specific terms; queries must add vocabulary beyond their subquestion; reasoning must not restate the subquestions and must explain each query's terms. Refined after retests: include the example term in at least one query; treat constraints as effects to examine; in initial mode, add a subquestion when goals may conflict | Commit `936883d`; `evidence/q1_games_creativity/`, `evidence/q2_language_apps/`, `evidence/q3_household_waste/` (`old_prompt_plan.json`, `notes.md`); commit `b227401`; `evidence/step2b_test_output.txt`; `new_prompt_plan_v2_run*.json` in the Q1–Q3 folders |
| Planner prompt: INITIAL MODE, REQUERY MODE and OUTPUT sections | Group, adapted (group rules were reworded; one reasoning bullet and the "exactly one query" line changed after checking the code) | Group rules kept and reworded. The bullet "For each subquestion, name the part of the RQ it covers that the others do not" moved from REASONING into INITIAL MODE, because the subquestions are fixed in requery mode. OUTPUT now says "exactly one query" per subquestion, matching the validation in `agent/planner.py` | Commit `936883d`; `evidence/step2_test_output.txt` |
| Planner prompt split into initial and requery versions | Individual (code change in planner.py and tests) | The single shared prompt became two prompts built from the shared sections plus each mode's own section, and the planner sends the one that matches the mode. Tests check that each prompt has only its own mode section, both have the shared sections, the rules the validation depends on are stated, and each mode sends its own prompt; these replace the old check for one exact sentence of the previous prompt, which was tied to the old wording. No other tests were edited | Commit `936883d`; `tests/test_planner.py`; `evidence/step2_test_output.txt` |
| OpenAlex retrieval | Group | Unchanged | `group-baseline` tag |
| Screening | Group | Unchanged | `group-baseline` tag |
| Count check | Group | Unchanged (fewer than 2 relevant publications triggers requery) | `group-baseline` tag |
| Controller | Group, adapted | Loop, count check and stop logic unchanged. It now selects the gaps for each requery target (relevant papers only), sends them to the planner, and writes one revision log entry per requery call | Commits `333c3ca`, `3638187` |
| Shared state (`agent/shared_state.py`) | Group, adapted | New fields declared for the planned version label, revision log, DOI counts, stop statuses, call log and cost; no behaviour change. Step 4a added `planner_queries` to `RevisionRecord`; step 7 added `without_doi` and per-DOI `results` to `DoiCheck`. Older saved states still load | Commits `71ca455`, `333c3ca`, `967558d`; `tests/test_shared_state_fields.py`; `evidence/step1_test_output.txt`, `evidence/step4a_test_output.txt`, `evidence/step7_test_output.txt` |
| Model setting | Group, adapted | The model name was previously hard-coded in 5 places and is now read by one helper that reads the optional `OPENAI_MODEL` setting. gpt-6-luna initially rejected temperature 0 on its own, therefore, an optional `OPENAI_REASONING_EFFORT` setting was introduced. With it, every LLM stage completed in the smoke tests. The default model is now gpt-6-luna with reasoning effort set to "none", and "off" sends no reasoning parameter, for gpt-4o-mini. Temperature stays 0 | Commits `499360f`, `525e396`, `b4e2d47`; `evidence/model_setting_test_output.txt`, `evidence/reasoning_setting_test_output.txt`, `evidence/default_switch_test_output.txt`; `evidence/smoke_test_gpt6luna/` |
| Requery logging | Individual | Each requery call appends one entry to `revision_log`: targets, gaps, old queries, the planner's raw queries (`planner_queries`, new field) and the queries actually queued, and the planner's reason, which was previously discarded. No entry when coverage is met or the iteration limit stops the loop | Commit `333c3ca`; `tests/test_controller_integration.py`, `tests/test_shared_state_fields.py`; `evidence/step4a_test_output.txt` |
| Gap-driven requery | Individual (added to the group's requery) | The requery planner now receives `target_gaps`: screening gaps from relevant papers only, the same gaps the revision log records. A new gap section in REQUERY MODE asks the planner to turn gaps into query-term changes and to name in its reasoning the gap each change responds to. Prompt version `individual-v3`. Four Q1 runs with v3: the requery ran in all four and found new relevant papers in two; the effect of gaps could not be judged (see **Limitations**). Only full adaptive runs can show the effect; planner-only evaluation does not pass gaps | Commit `3638187`; `evidence/step4b_test_output.txt`; `evidence/q1_games_creativity/adaptive_run_v3_attempt2/`, `adaptive_run_v3/` (failed attempt); `evidence/q1_games_creativity/notes.md` |
| Post-loop assessment | Group | Unchanged | `group-baseline` tag |
| Stop status | Group, adapted | `operational_limit_reached` did not say which limit stopped a run, so new runs report `iteration_limit_reached` or `budget_exhausted`; the old value is kept so older saved states still load. When both apply, detection order decides: a budget crossed by the final iteration's last call is reported as the iteration limit, and the skipped assessment is shown as `skipped_budget`. The report writer has a caveat for each new status | Commit `261b2a0`; `tests/test_controller_integration.py`, `tests/test_end_to_end.py`, `tests/test_report_writer_unit.py`; `evidence/step5_test_output.txt` |
| Comparison runner (`evaluation/run_comparison.py`) | Group, adapted | Added flags, each forwarded only when given, so default runs and manifests are unchanged: `--check-dois` (adaptive only; the baseline's saved state is checked afterwards with `evaluation/check_baseline_dois.py`); the three rate flags, sent to both systems so both cost estimates use the same rates; and `--baseline-max-results-per-query` (baseline only), because with one query and 3 results the baseline would see at most 3 papers against the adaptive agent's 12 in Q1, which would confound the comparison with retrieval volume. Comparison runs recorded for Q1–Q3. Only Q1 used the requery; Q2 and Q3 met coverage in the first round. Q2 and Q3 one run each, Q1 four runs (three repeats); results are indicative, not conclusive. | Commits `6e7cf94`, `dd414d1`, `fb67b40`, `df4486c`, `5956110`, `bb893b4`, `fac1a7a`; `tests/test_run_comparison.py`; `evidence/step8a_test_output.txt`, `evidence/step8b_test_output.txt`; `comparison_run/` in the Q1–Q3 folders; `repeat_runs/` in the Q1 folder; Q1–Q3 `notes.md` |
| Call log and cost | Individual (cost method reused from the group baseline) | Each API call is logged in `call_log` with stage, model, and input and output tokens (OpenAlex calls counted separately), through one central recorder. Cost is estimated with the baseline's `estimate_cost` before the report is written, from rates given with `--input-usd-per-million`, `--output-usd-per-million` and `--retrieval-usd-per-call`; it is labelled as an estimate from user-supplied rates, and unknown parts show as "unknown", never 0. Not logged: the input parser call and failed or refused calls; failed runs get no estimate | Commit `dcc7118`; `tests/test_api_usage.py`, `tests/test_end_to_end.py`; `evidence/step6_test_output.txt` |
| Crossref DOI count | Individual | Opt-in (`--check-dois`, off by default): counts how many DOIs of cited publications (the report's Supporting Publications) have a Crossref record, and saves the counts and per-DOI results in `doi_check`. A reference check only: "no Crossref record" does not mean a wrong DOI (DataCite DOIs return 404) and says nothing about quality, relevance or sufficiency. One lookup at a time with a 0.25 s pause, to stay under the public pool's 5 requests per second (Crossref, n.d.a), no retries, outside the API and token budget; an optional contact email is read only from `CROSSREF_MAILTO`. `evaluation/check_baseline_dois.py` applies the same rule to a baseline's `selected_publications` without changing baseline code. Run live in the Q1–Q3 comparison runs (adaptive) and on the Q1–Q3 baseline states | Commits `967558d`, `3c1eec0`; `tests/test_crossref_check.py`, `tests/test_controller_integration.py`; `evidence/step7_test_output.txt`; `baseline_doi_check.json` in the Q1–Q3 `comparison_run/` folders | 
| Version label | Individual | Saves PLANNER_PROMPT_VERSION, currently `individual-v3`, in the adaptive agent's saved state (including failed snapshots and comparison runs), tying the output to the planner prompt that produced it. Earlier values: `group` (the group's prompt, never run with a label), `individual-v1` (`936883d`), `individual-v2` (`b227401`); the requery gap section was added in v3 (`3638187`). Baseline and planner-only runs carry no label. Runs before step 3 are unlabelled and identified by the commit recorded in their notes (group prompt up to `1d025d3`) | Commits `73d1ed0`, `3638187`; `tests/test_main.py`; `evidence/step3_test_output.txt` |
| Report writer | Group, adapted | Structure unchanged. Added lines: a caveat for each new stop status (section 3); the cost estimate, labelled as an estimate from user-supplied rates with unknown parts shown as "unknown" (section 3); and, when `--check-dois` is used, the line "DOIs with Crossref metadata; a reference check only" with checked, found, no-Crossref-record, error and without-DOI counts (section 5). No LLM calls | Commits `261b2a0`, `dcc7118`, `967558d`; `tests/test_report_writer_unit.py`; `evidence/step5_test_output.txt`, `evidence/step6_test_output.txt`, `evidence/step7_test_output.txt` |
| Tests | Group, extended | All tests are in `tests/` (19 files) and run offline: `tests/conftest.py` blocks network access and sets a dummy key. Unit tests per module, controller integration tests (`test_controller_integration.py`) and end-to-end tests with mocked HTTP and SDK transports (`test_end_to_end.py`). New files: `test_api_usage.py`, `test_crossref_check.py`, `test_model_setting.py`, `test_shared_state_fields.py`. Extended: `test_controller_integration.py`, `test_end_to_end.py`, `test_main.py`, `test_planner.py`, `test_report_writer_unit.py`, `test_run_comparison.py`. Changed expected values were planned replacements, not loosened assertions (see the step 5 and step 7 commit messages and the planner-split row). Functional test added after the Q1 screening refusal: the second screening batch is refused with a usage-policy 400, and the failed snapshot keeps the first batch's scores and findings, leaves the refused papers unscreened, and its report states that execution failed. Test only; the agent code was unchanged and the test passed, so no remediation entry. Retry exhaustion (unit test, no agent change): a timeout, a connection error or an HTTP 503 on all three attempts raises the error, and every attempt is counted in `api_calls`. Before this, retries were tested only where one succeeded. The test passed on its first run, so there is no remediation entry. Tests: 325 at the group baseline, 442 now | `evidence/baseline_test_output.txt`, `evidence/post_fix_test_output.txt`, `evidence/step1_test_output.txt` to `evidence/step8b_test_output.txt`, the three model-setting outputs; commits `43915d3`, `12fa488`; `evidence/functional_screening_refusal_test_output.txt`, `evidence/functional_retry_exhaustion_test_output.txt`, `evidence/clean_install_test_output.txt`; `evidence/remediation_log.md` |
| Import in `agent/baseline_report.py` | Group, fixed individually | One-line import fix so the documented test and run commands work without a `PYTHONPATH` workaround | Commit `55e5e51`; `evidence/remediation_log.md`; `evidence/post_fix_test_output.txt` |
| Setup and documentation | Individual | Added `.env.example`; git-ignored the agent's `reports/`, `scoring/` and `scoring_key/` folders and `.venv/`; rewrote the README | Commits `6d8c9f1`, `d99094d`, `d660aa3`, `8546091`, `6754b93`, `2a2a08f`, `dcbabe8`; `evidence/remediation_log.md` |
| Blinded paper labelling (`evaluation/build_scoring_workbook.py`) | Individual (new evaluation script; agent unchanged) | Checks the model's relevance scores against human labels. All 20 papers from the Q1 comparison run are shuffled and shown with title and abstract only; a separate key records which system retrieved each paper and the model's score. My labels matched the model on 6 of 9 adaptive papers and were one point higher on 3. Partially blinded, one rater: indicative only. The two run-1 reports were also scored unblinded on a 0–2 rubric (coverage, neutrality, sufficiency, query usefulness): baseline 4 of 8, adaptive 6 of 8. | Commits `6754b93`, `c237eb5`, `dee04fa`; `evidence/q1_games_creativity/paper_labelling/`, `evidence/q1_games_creativity/report_rubric/` ; Q1 `notes.md` |

## 8. Limitations

- **Model changes**: The group version used gpt-4o-mini, which OpenAI shuts down on 14 January 2027 (OpenAI, n.d.a), so the agent now defaults to gpt-6-luna with reasoning effort "none". Earlier runs (old-prompt plans, the first Q1–Q3 baselines and the group's evaluation metrics) used gpt-4o-mini and are not directly comparable with later runs; until the shutdown date they can be reproduced with `OPENAI_MODEL=gpt-4o-mini` and `OPENAI_REASONING_EFFORT=off`.
- **Content filter**: The first v3 Q1 run was refused at screening by OpenAI's content filter (`evidence/q1_games_creativity/adaptive_run_v3/`). The refusal did not repeat, but the agent has no fallback: one refused screening batch fails the whole run. A test confirms that a refused screening batch keeps the papers already screened in the failed state.
- **Citation verification**: The assessment can only cite papers that were screened as relevant, but currently nothing checks whether a cited paper supports its claim, which is a known weakness of LLM-generated citations (Gao *et al.*, 2023). Claim-support verification is suggested as future work.
- **Costs**: The input parser call and failed or refused calls are not logged, and failed runs get no cost estimate.
- **Relevance threshold**: A paper counts as relevant with a score of 3 or more, and a subquestion as covered with 2 relevant papers. These thresholds were not tuned and could be optimised in future work.
- **Abstract-only evidence**: Only papers with an abstract are retrieved. Full texts are not read, and papers without an abstract are never screened.
- **Gaps**: The effect of gaps could not be judged, because the six requery targets in the four Q1 runs show no pattern. Planner-only evaluation does not pass gaps, and gaps found in the last round are never used.
- **Count rule**: A paper is screened once, for the subquestions it was first found for. If a later query for another subquestion finds it again, it is counted for that subquestion too without being judged against it, so coverage can be met without new evidence. This happened in Q1 run 4.
- **Variation**: Both systems vary between runs with identical settings. The baseline's synthesis differed even though the model received exactly the same request each time (same papers, same prompt, temperature 0), and one paper's screening score changed from 2 to 3, at the relevance threshold, under different plans. This is consistent with the known inconsistency of LLM judges (Zheng *et al.*, 2023). Each run is therefore one sample.

## 9. Future Work (not implemented or tested)

Each item follows from a limitation (see section 8) or a result (see section 6).

**1. Retrieval and planning**
- **Query rule against chained exact phrases:** An initial Q1 query joining several quoted phrases returned no results. A planner rule against chaining quotes could be tested.
- **Gaps for targets with no relevant paper:** These targets get no gaps (subq2 in Q1 runs 1–3). Gaps from the papers screened as not relevant mostly describe off-topic content and could be tested as drift terms, meaning topics to avoid.
- **Leveraging gaps from every round:** Gaps found in the last round are never used, and the final assessment's evidence gaps are not fed back into the loop.

**2. Agent loop**
- **Distinct papers per subquestion:** Check a re-found paper's fit to the new subquestion before counting it, or require distinct papers per subquestion (Q1 run 4 met coverage by counting one paper twice).
- **Reporting empty retrieval:** A run that finds nothing ends as `iteration_limit_reached`; the status and report should say that no papers were retrieved.
- **Fallback for a refused screening batch:** Retry the batch in smaller parts or skip it with a note, instead of failing the whole run.

**3. Verification and evaluation**
- **Human review:** Score the claims in the `human_review` CSVs to check whether cited papers support the claims.
- **Paper-level labels:** Testing the relevance threshold needs paper-level labels, for example a small pooled labelled set.
- **Claim-support verification:** An automatic check that each cited abstract supports its claim.
- **Repeated screening scores:** One paper moved from 2 to 3, at the threshold, under different plans; a direct test with identical input would settle whether screening scores vary.
- **Re-validating the judges on gpt-6-luna:** Recheck the screening and sufficiency metrics against the existing labels, since they were computed on the earlier`gpt-4o-mini` model (commit b41483f).
- **More runs and questions:** Several runs per question for Q2 and Q3, and more questions, to measure variation and the effect of the requery and gaps.

**4. Cost and token caps**
- **Cost against the baseline:** Across Q1–Q3 the adaptive agent used 2.6–4.4 times the tokens and up to 5.5 times the estimated cost of the baseline, without a better sufficiency verdict in these runs; more runs with human review would show whether the extra cost buys better evidence.
- **Hard token cap:** The budget is checked before each call, so a run can end above it (Q1 v3 attempt 2 used 17,393 tokens against a limit of 15,000).

## 10. Libraries and Tools 

**External services**
- **Crossref REST API**: checks whether cited DOIs have a Crossref record (Crossref, n.d.b; Hendricks *et al.*, 2020). This is a reference check, not a judgement of source quality.
- **OpenAI API**: `gpt-6-luna` by default (OpenAI, n.d.b), reasoning effort "none", for input parsing, planning, screening, assessment and the baseline synthesis. `gpt-4o-mini` was used for the earlier runs in `evidence/` (see Limitations).
- **OpenAlex API**: the open scholarly database used for all literature searches (Priem, Piwowar and Orr, 2022). 

**Python** 3.12.10 with the packages in `requirements.txt` (Python Software Foundation, n.d.a):
- `openai`: OpenAI Python SDK for all model calls (OpenAI, n.d.c).
- `pydantic`: schemas and validation for the research state, plans and model responses (Pydantic, n.d.).
- `requests`: HTTP calls to OpenAlex and Crossref (Requests, n.d.). 
- `python-dotenv`: loads the API keys and optional settings from `.env` (Kumar, n.d.).
- `openpyxl`: reads and writes the evaluation workbooks (`evaluation/`) (Gazoni and Clark, 2024).
- `scikit-learn`: used only by the archived `archive/evaluate_relevance.py` (precision, recall and F1), which one test still imports (Pedregosa *et al.*, 2011).

**Testing** (offline; no API keys or network needed)
- `pytest`, installed separately, runs the unit, integration (`tests/test_controller_integration.py`) and end-to-end (`tests/test_end_to_end.py`) tests (pytest-dev, n.d.).
- Mock objects (`unittest.mock`, pytest `monkeypatch`) replace the model and OpenAlex calls (Python Software Foundation, n.d.b).
- An `httpx` mock transport (installed with `openai`) returns fake API responses, so the real SDK parsing is tested (Encode, n.d.).
- `tests/conftest.py` blocks all network access, so no test can make a real call.

**Data and output formats**: 
- JSON (saved run state, evidence), CSV (human review export), XLSX (evaluation and scoring workbooks), Markdown text (reports).

**Development tools**
- **git**: version control (Git, n.d.).
- **Visual Studio Code** with the project's virtual environment (Microsoft, n.d.).
- **Claude Code** (Anthropic, n.d.) with the Opus 5.5 model, was used for development assistance supporting reading and checking the code, running the offline tests, and drafting initial documentation. The design choices, test design, the comparison runs, scoring and analysis are my own, and I reviewed and tested all output including documentation.

## 11. References 

Association for Computing Machinery (2018) *ACM Code of Ethics and Professional Conduct*, principles 1.5–1.7. Available at: https://www.acm.org/code-of-ethics (Accessed: 9 December 2026).

Amershi, S. *et al.* (2019) 'Guidelines for human-AI interaction', in *Proceedings of the 2019 CHI Conference on Human Factors in Computing Systems*, paper 3, pp. 1–13. Available at: https://doi.org/10.1145/3290605.3300233

Anthropic (n.d.) 'Claude Code overview'. Available at: https://docs.anthropic.com/en/docs/claude-code/overview (Accessed: 13 December 2026).

Buckley, C. *et al.* (2007) 'Bias and the limits of pooling for large collections', *Information Retrieval*, 10(6), pp. 491–508. Available at: https://doi.org/10.1007/s10791-007-9032-x

Crossref (n.d.a) 'Access and authentication'. Available at: https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/ (Accessed: 14 December 2026).

Crossref (n.d.b) 'REST API'. Available at: https://www.crossref.org/documentation/retrieve-metadata/rest-api/ (Accessed: 14 December 2026).

Encode (n.d.) 'HTTPX'. Available at: https://www.python-httpx.org/ (Accessed: 13 December 2026).

Gao, T. *et al.* (2023) 'Enabling large language models to generate text with citations', in Bouamor, H., Pino, J. and Bali, K. (eds.) *Proceedings of the 2023 Conference on Empirical Methods in Natural Language Processing*. Singapore: Association for Computational Linguistics, pp. 6465–6488. Available at: https://doi.org/10.18653/v1/2023.emnlp-main

Gazoni, E. and Clark, C. (2024) 'openpyxl: A Python library to read/write Excel 2010 xlsx/xlsm files' (version 3.1.5). Available at: https://openpyxl.readthedocs.io/ (Accessed: 13 December 2026).

Git (n.d.) 'Git'. Available at: https://git-scm.com/ (Accessed: 13 December 2026).

Hendricks, G., Tkaczyk, D., Lin, J. and Feeney, P. (2020) 'Crossref: The sustainable source of community-owned scholarly metadata', *Quantitative Science Studies*, 1(1), pp. 414–427. Available at: https://doi.org/10.1162/qss_a_00022 (Accessed: 14 December 2026).

Kumar, S. (n.d.) 'python-dotenv' (version 1.2.4). Available at: https://github.com/theskumar/python-dotenv (Accessed: 13 December 2026).

Microsoft (n.d.) 'Visual Studio Code'. Available at: https://code.visualstudio.com/ (Accessed: 13 December 2026).

OpenAI (n.d.a) 'Deprecations'. Available at: https://developers.openai.com/api/docs/deprecations (Accessed: 9 December 2026).

OpenAI (n.d.b) 'GPT-6 Luna'. Available at: https://developers.openai.com/api/docs/models/gpt-6-luna (Accessed: 9 December 2026).

OpenAI (n.d.c) 'OpenAI Python API library' (version 3.66.0). Available at: https://github.com/openai/openai-python (Accessed: 13 December 2026).

OpenAI (n.d.d) 'Pricing'. Available at: https://developers.openai.com/api/docs/pricing (Accessed: 14 December 2026).

Pedregosa, F. *et al.* (2011) 'Scikit-learn: Machine Learning in Python', *Journal of Machine Learning Research*, 12, pp. 2825–2830. Available at: https://jmlr.org/papers/volume12/pedregosa11a/pedregosa11a.pdf (Accessed: 13 December 2026).

Priem, J., Piwowar, H. and Orr, R. (2022) ‘OpenAlex: A fully-open index of scholarly works, authors, venues, institutions, and concepts’, *arXiv* preprint. Available at: https://doi.org/10.48550/arXiv.2205.01833

Pydantic (n.d.) 'Pydantic documentation' (version 2.14.4). Available at: https://docs.pydantic.dev/ (Accessed: 13 December 2026).

pytest-dev (n.d.) 'pytest documentation' (version 9.2.0). Available at: https://docs.pytest.org/ (Accessed: 13 December 2026).

Python Software Foundation (n.d.a) 'Python 3.12 documentation'. Available at: https://docs.python.org/3.12/ (Accessed: 13 December 2026).

Python Software Foundation (n.d.b) 'unittest.mock — mock object library'. Available at: https://docs.python.org/3/library/unittest.mock.html (Accessed: 13 December 2026).

Requests (n.d.) 'Requests: HTTP for Humans' (version 2.34.2). Available at: https://requests.readthedocs.io/ (Accessed: 13 December 2026).

Sumers, T.R. *et al.* (2024) 'Cognitive Architectures for Language Agents', *Transactions on Machine Learning Research*. Available at: https://arxiv.org/abs/2309.02427 (Accessed: 9 December 2026).

Wang, L. *et al.* (2023) 'Plan-and-solve prompting: improving zero-shot chain-of-thought reasoning by large language models', *Proceedings of the 61st Annual Meeting of the Association for Computational Linguistics* (Volume 1: Long Papers). Toronto, Canada: Association for Computational Linguistics, pp. 2609-2634. Available at: https://doi.org/10.18653/v1/2023.acl-long.147

Weidinger, L. *et al.* (2021) 'Ethical and social risks of harm from language models', *arXiv* preprint. Available at: https://doi.org/10.48550/arXiv.2112.04359

Yao, S. *et al.* (2023) 'ReAct: synergizing reasoning and acting in language models', *The Eleventh International Conference on Learning Representations (ICLR 2023)*. Available at: https://arxiv.org/abs/2210.03629 (Accessed: 9 December 2026).

Zheng, L. *et al.* (2023) 'Judging LLM-as-a-judge with MT-Bench and Chatbot Arena', in *Advances in Neural Information Processing Systems 36 (NeurIPS 2023), Datasets and Benchmarks Track*. Available at: https://doi.org/10.48550/arXiv.2306.05685