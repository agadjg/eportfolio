# Academic research agent (individual version)

## 1. Purpose and overview

This agent helps with the early stage of a literature search. It takes a research question and returns a short report on the academic evidence it found. The report is a starting point for human reading, not a systematic review, and its sources should be checked by a person.

A run works through these stages:

1. **Input.** The question, plus optional minimum citation count and year range, is read either by an LLM input parser or, with `--structured-input`, exactly as given.
2. **Plan.** The planner (`agent/planner.py`) splits the question into 2–4 subquestions (`subq1`, `subq2`, …) and writes a search query for each.
3. **Search.** Each query is sent to OpenAlex (`agent/openalex_retrieval.py`). Only works with an abstract are kept.
4. **Screen.** An LLM judge (`agent/screening_judge.py`) scores each publication's relevance to the question (score 3 or above counts as relevant). It also records key findings and, for each subquestion, what the paper does not cover.
5. **Count check.** Plain code in `agent/controller.py` counts relevant publications per subquestion. A subquestion with fewer than 2 is treated as under-covered.
6. **Requery.** If some subquestions are under-covered and the iteration limit allows it, the planner writes new queries for those subquestions only, and the search and screening steps repeat. The planner currently receives counts for each target subquestion, not the screening gaps.
7. **Assess.** After the loop, one LLM call (`agent/assessment_judge.py`) summarises the relevant evidence and decides whether it is sufficient.
8. **Report.** `agent/report_write.py` writes a text report without any LLM call. The run's state is saved as JSON alongside a CSV for human review.

The run stops when every subquestion is covered, when no new queries are produced, or when an iteration, API call or token limit is reached. The repository also contains a fixed-search baseline (`agent/baseline.py`) used for comparison. It runs fixed queries and a single synthesis step, without the planner, screening judge or assessment judge.

### Planned individual changes (not yet implemented)

This list will be updated as each change is built and tested.

- [ ] Own planner prompts: separate prompts for initial planning and requery, with a version label saved in the run state.
- [ ] Gap-driven requery: pass the screening gaps for each under-covered subquestion to the requery step, and keep a revision log (gap, previous queries, new query, reason).
- [ ] Split stop status: replace the single `operational_limit_reached` outcome with separate iteration-limit and budget outcomes.
- [ ] Per-call log and cost: record each API call's stage and token use, and estimate cost with the same method as the baseline.
- [ ] Crossref DOI count: an optional check of how many cited DOIs have a Crossref record. This is a reference check, not a judgement of source quality.

## 2. Install and run

### Requirements

- Python 3.11 or 3.12 (as recommended in `requirements.txt`). The commands below were checked with Python 3.12.10.
- Dependencies: `python -m pip install -r requirements.txt`.
- pytest is needed for the tests but is not listed in `requirements.txt`. Install it separately with `python -m pip install pytest`. The tests were checked with pytest 9.2.0.
- An `OPENAI_API_KEY` for live runs. `OPENALEX_API_KEY` is optional. Keys are read from a `.env` file through python-dotenv, which searches upwards from the code, so a `.env` at the repository root is found. `.env` is listed in the root `.gitignore`; never commit it.
- TODO: an `.env.example` file does not exist in the repository, although the group README referred to one. Add one or remove this note.

### Where to run from

Run every command from this folder, `agents/academic_research_agent/`. Running from the top of the `eportfolio` repository fails, because the `agent` package and `tests` folder live here.

```bash
cd agents/academic_research_agent
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install pytest
```

### Tests (offline)

```bash
python -m pytest -q tests
```

Checked on 8 December 2026 after the import fix (commit `55e5e51`), in a clean shell with no `PYTHONPATH` set: 325 passed. `tests/conftest.py` sets a dummy OpenAI key and blocks network access, so the tests make no API calls and need no real keys. The full output is in `evidence/post_fix_test_output.txt`.

### Agent

Live runs call OpenAI and OpenAlex and may cost money.

```bash
python -m agent.main
```

This asks for a research question at the prompt. Checked to start and reach the prompt; no live run was made during the check.

To skip the LLM input parser and pass the question and filters directly:

```bash
python -m agent.main --structured-input --question "How do bedtime routines affect children's sleep?" --min-citations 5 --year-from 2015 --year-to 2026
```

The filter flags (`--min-citations`, `--year-from`, `--year-to`) only work together with `--structured-input`.

Limits and their defaults in `agent/main.py`:

| Flag | Default |
|---|---|
| `--max-iterations` | 1 |
| `--max-api-calls` | 20 |
| `--max-tokens` | 15000 |
| `--max-results-per-query` | 3 |
| `--reports-dir` | `reports/` in this folder |

These limits are checked by the agent between requests; they are not spending caps on your OpenAI account.

### Comparison with the baseline

```bash
python -m evaluation.run_comparison \
  --question "How does generative AI affect critical thinking among undergraduate students?" \
  --year-from 2020 --year-to 2026 \
  --max-iterations 2 \
  --output-dir reports/comparison_01
```

This runs the adaptive agent and then the baseline with the same question, filters and limits (limits apply to each workflow separately). The output directory must not already exist. Only `--help` has been checked for this command since the import fix; it has not yet been run live.

For comparison runs:

- **`--max-iterations 2`**: with the default of 1 the requery step never runs, so the comparison would not test adaptation. A value of 2 allows the initial search plus one requery round.
- **`--structured-input`**: the question is used exactly as written, so both systems receive the same question and filters without an LLM rewording it. `run_comparison` adds this flag to the adaptive run automatically. Pass it yourself if you run `agent.main` separately for a comparison.

The baseline can also be run on its own (live API calls; `--help` checked only):

```bash
python -m agent.baseline --question "<research question>" --output-dir reports/<new_folder>
```

### Where output goes

- Agent state: `research_state_<timestamp>.json` and `human_review_<timestamp>.csv` in `--reports-dir`.
- Literature report: `reports/literature_report_<timestamp>.txt` in this folder. This location ignores `--reports-dir`.
- Failed runs: `failed_research_state_<timestamp>.json` and a matching `.txt` report in `--reports-dir`.
- Comparison runs: `comparison.json`, `adaptive/` and `baseline/` inside `--output-dir`.
- TODO: this folder's `reports/` is not covered by the root `.gitignore` (which only ignores a top-level `/reports/`), so run outputs will show as untracked files. Decide whether to ignore it.

## 3. Provenance

The architecture and setup are based on the group version of this agent; the original is kept at the Git tag `group-baseline`.

| Component | Source (group or individual) | What changed and why | Evidence |
|---|---|---|---|
| Planner initial prompt | | | |
| Planner requery mode | | | |
| OpenAlex retrieval | | | |
| Screening | | | |
| Count check | | | |
| Controller | | | |
| Requery logging | | | |
| Post-loop assessment | | | |
| Stop status | | | |
| Call log and cost | | | |
| Crossref DOI count | | | |
| Version label | | | |
| Report writer | | | |
| Tests | | | |

## 4. Acknowledgements

- **OpenAI** `gpt-4o-mini`, used through the OpenAI Python SDK for input parsing, planning, screening, assessment and the baseline synthesis.
- **OpenAlex** (https://openalex.org), the open scholarly database used for all literature searches.
- **Python libraries** from `requirements.txt`: `openai`, `pydantic`, `python-dotenv`, `requests`, `openpyxl` (workbook evaluation scripts) and `scikit-learn`. TODO: no use of scikit-learn was found in `agent/` or `evaluation/`; confirm whether it is still needed. Tests use `pytest`.
- **The group members** who built the original agent. TODO: add names if appropriate.
- **Claude Code** (Anthropic) was used for development assistance: reading and checking the code, running the offline tests, and drafting documentation.

## 5. Limitations

TODO: to be written.
