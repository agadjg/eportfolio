# Q1 demonstration run (recorded)

This is the recorded demonstration run of the adaptive agent on Q1. It is a separate run from the scored Q1 comparison run (`evidence/q1_games_creativity/comparison_run/`), with demonstration settings, and is not scored: no labelling, rubric or baseline comparison was done for it.

## Run
- Date: 24/12/2026
- Commit: be60bfa (fresh clone of the pushed branch)
- Model: gpt-6-luna, reasoning effort none (code defaults)
- Command: PYTHONDONTWRITEBYTECODE=1 python -m agent.main --max-iterations 2 --max-tokens 30000 --max-results-per-query 2 --check-dois --input-usd-per-million 0.10 --output-usd-per-million 0.50 --retrieval-usd-per-call 0 --reports-dir reports/demo_q1_run2
- Question at the prompt: "How is digital game engagement associated with creative personality traits among teenagers? Publications from 2015 to 2026."
- Rates: input $0.10 / output $0.50 per 1M tokens (OpenAI, n.d.d); OpenAlex treated as free (retrieval $0)
- Differs from the scored run: question typed at the prompt and read by the input parser (not `--structured-input`), 2 results per query (not 3), adaptive agent only.

## Results
- Stop status: iteration_limit_reached (2 of 2) with subq2 unresolved
- 9 API calls: (4 OpenAlex retrieval, 5 OpenAI)
- Input tokens: 10,616, output tokens: 3,294 (13,910 in total; limit 30,000)
- Estimated cost: $0.0027 (LLM only; retrieval $0)
- Runtime: 35.8 s
- Publications: 8 retrieved, 4 relevant (subq1: 3, subq2: 1), published 2017–2026
- DOIs with a Crossref record: 3 of 3 checked; 1 cited publication has no DOI

**Requery**: 
After the first round both subquestions had fewer than 2 relevant papers, so both were sent back to the planner for new queries. The planner received two screening gaps for each subquestion, taken from their relevant papers:
- subq1: The abstract did not identify creative personality traits or their association with game engagement, did not say how engagement or traits were operationalised, and gave no teenager-specific results.
- subq2: The study did not examine game engagement or compare its forms or intensity, and did not relate the creativity and personality dimensions to gaming.

The new queries added measurement and study-design terms for subq1 (creative personality scale, psychometric measurement, correlational study) and engagement terms for subq2 (play duration, genre, gameplay motivation, dose response). subq1 reached 3 relevant papers, while subq2 stayed at 1, below the threshold of 2.

## Files
- `research_state_20261224_120053_603683.json`: saved state, including `revision_log`
- `human_review_20261224_120053_603683.csv`: human-review export
- `literature_report_20261224_120051.txt`: literature report (the agent saves it in `reports/`; copied into `evidence/q1_demo_run/`).

The state's `human_review_path` was changed from the local absolute path to the repository-relative path; the files are otherwise unchanged. An earlier run of the same question was used to prepare the recording; it is not part of the evidence but is kept locally as a backup. 
