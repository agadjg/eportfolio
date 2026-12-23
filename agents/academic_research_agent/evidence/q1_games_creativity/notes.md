# Run notes

# Original model: gpt-4o-mini, OPENAI_REASONING_EFFORT=off

## Old-prompt plan run on gpt-4o-mini
- Date: 9/12/2026
- Commit: 70cbfd1 
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q1_games_creativity --output evidence/q1_games_creativity/old_prompt_plan.json
- Result status (accepted / rejected): accepted
- Tokens / cost: not recorded by the planner evaluation script; one gpt-4o-mini call

**Notes:** The initial planner generated 2 subquestions, the minimum allowed.
Overall, a good basis; the questions are distinct and useful and capture the important aspects of the research question, but do not mention specific trait examples (e.g. openness, divergent thinking) or specific engagement metrics (e.g. types of games and time played). While subq1 is neutral, subq2 assumes a positive developmental effect ("influence the development of creative personality traits"), not allowing for negative or null findings. It matches the predicted assumption of positivity bias as per initial pilot testing.
Each query is just the subquestion turned into search words, and the reasoning repeats the subquestions rather than justifying the choices. The plan leans positive. 

**Observations:** As predicted, the old prompt produced a positively framed plan.

## Baseline run on gpt-4o-mini
- Date:  9/12/2026
- Commit: b5ee2e9
- Command (all flags): python -m agent.baseline --question "How is digital game engagement associated with creative personality traits among teenagers?" --output-dir evidence/q1_games_creativity/baseline_run --year-from 2015 --year-to 2026 --input-usd-per-million 0.15 --output-usd-per-million 0.60 
- Stop status: completed
- API calls / retrieval calls: 2 / 1 (one OpenAlex search with the question as the only query, one synthesis call)
- Input / output tokens: 3,270 / 492 (usage complete)
- Price rates used and source: $0.15 / $0.60 per 1M input / output tokens (OpenAI, n.d.d)
- Estimated cost: $0.00079 (LLM only)
- Runtime: 14.2 s

**Notes:** 20 publications found, 8 were selected. None of the 8 is about creativity or creative traits. Two are about game or gadget addiction, one is about HEXACO personality and eSports engagement, while the others are about teenagers' digital socialisation, bullying or financial behaviour. Additionally, 3 of the 8 publications have no real abstract. Their "abstract" is the same description of the "Child in a Digital World" forum. Also one publication has UNEP disclaimer instead of an abstract.
The synthesis judged the evidence insufficient stating that the literature "lacks a direct focus on creative personality traits". 
4 claims, 2 evidence gaps, 2 limitations, 0 contradictions. 

**Observations**: The baseline judged the evidence insufficient. Its papers drift into addiction and general digital life rather than creativity. 

# New Model: gpt-6-luna, reasoning effort none

## Adaptive run (gpt-6-luna smoke test)

- Date: 10/12/2026
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m agent.main --structured-input --max-iterations 2 --year-from 2015 --year-to 2026 --question "How is digital game engagement associated with creative personality traits among teenagers?" --reports-dir evidence/smoke_test_gpt6luna/q1_adaptive_run
- Rates: input $0.10 / output $0.50 per 1M tokens (OpenAI, n.d.d)
- API calls / tokens: 9 / 13,321 (limit 15,000)
- Cost: not recorded (the adaptive agent logged costs only from commit dcc7118)
- Result: finished, status operational_limit_reached (iteration limit, 2 of 2), subq1 unresolved
- Runtime: 26.2 s
- Output files: `evidence/smoke_test_gpt6luna/q1_adaptive_run/` (research_state_20261210_094909_647338.json, human_review_20261210_094909_647338.csv, report.txt)

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers?"
**Evidence found**: 8 publications
**Results**: One requery ran for subq1 added "correlational study", but resulted in one relevant paper, while subq2 had 3 relevant papers. Most papers centre on gaming disorder, general personality, streaming or mindfulness but none covers creative traits. Also, there is a record duplication that was not merged. The title is the same "Does video game playing stimulate mindfulness?" but it has different OpenAlex IDs (W7117548651, W7118985357) linking to different publication pages. 
**Comparison**: The assessment judge concluded that evidence is insufficient "none of the abstracts reports the requested association", which is consistent with gpt-4o-mini Q1 baseline.

## Q1 baseline run (gpt-6-luna)
- Date: 10/12/2026
- Commit: 525e396
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m agent.baseline --question "How is digital game engagement associated with creative personality traits among teenagers?" --output-dir evidence/smoke_test_gpt6luna/q1_baseline_run --year-from 2015 --year-to 2026 --input-usd-per-million 0.10 --output-usd-per-million 0.50
- Rates: input $0.10 / output $0.50 per 1M tokens (OpenAI, n.d.d)
- Calls / tokens: 2 (1 retrieval, 1 synthesis) / 3,268 in, 678 out
- Cost estimate: $0.00067 (LLM only)
- Result: completed
- Runtime: 7.5 s
- Output folder: `evidence/smoke_test_gpt6luna/q1_baseline_run/` (state.json, report.md, evidence.json)

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers?"
**Evidence found**: 8 publications
**Results**: gpt-6-luna is more specific in naming the missing aspects such as no teenage sample, no creativity measures. It also labels the addiction study as "not the requested outcome" vs focusing wrongly on addiction. It also warns that the eSports survey does not show causation.
**Comparison**: The same 8 selected papers were retrieved as in the gpt-4o-mini Q1 baseline results. The input tokens are also almost identical (3,268 vs 3,270), so the differences come from the model itself and reasoning setting only. The evidence was judged as insufficient in both cases.

## Q1 adaptive run with input parser
- Date: 10/12/2026
- Commit: 525e396
- Parser output printed in terminal only:
Interpreted research request: "research_question": "How is digital game engagement associated with creative personality traits among teenagers?", "min_citations": 0, "year_from": 2015, "year_to": 2026
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m agent.main --max-iterations 2 --question "How is digital game engagement associated with creative personality traits among teenagers? Only publications from 2015 to 2026." --reports-dir evidence/smoke_test_gpt6luna/q1_parser_run
- API calls / tokens: 9 / 13,757 recorded; the input parser call is not counted in the state, so 10 calls in total
- Cost: not recorded (the adaptive agent logged costs only from commit dcc7118)
- Result: status coverage_met after 2 iterations: coverage subq1: 3, subq2: 2
- Runtime: 30.4 s
- Output files: `evidence/smoke_test_gpt6luna/q1_parser_run/research_state_20261210_111844_296262.json` and `human_review_20261210_111844_296262.csv`

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers? Only publications from 2015 to 2026."
**Evidence found**: 8 publications from 2018–2023.
**Results**: The parser separated the year range from the question. The planner received the same question as in the structured-input run. However, it generated different subquestions and queries. 
Interestingly, the new model did not provide the same plan twice. Only 4 of 8 publications overlap with that run. There are 3 qualified claims focused on broad personality traits in teenage samples (aged 16–19 and 12–17) and gaps stating that no study measures creative personality directly.
**Comparison**: The evidence was still insufficient.

## New-prompt plan with gpt-6-luna (v1: run 1 and 2)
- Date: 11/12/2026
- Commit: b230c76
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q1_games_creativity --output evidence/q1_games_creativity/new_prompt_plan_run1.json (run2: same, output new_prompt_plan_run2.json)
- Result: both accepted, 2 subquestions each

**Results**: 
- Neutral subquestions (overall association and measurement; variation by type or intensity). 
- Queries add terms not in the subquestions (openness, divergent thinking, psychometric measures, correlational study, frequency, duration, genre).
- Reasoning states the mapping and what each subquestion adds instead of repeating them. 
The two runs differ in wording and queries (run1 adds divergent thinking and dose response, run2 creative disposition).

**Observations and Improvements**: 
Positive bias was corrected; reworded queries, vague construct was mapped and stated. Game types partly covered via "genre", "mode".

## New-prompt plan with gpt-6-luna: Additional v2 run for regression test 
- Date: 11/12/2026; commit b227401; gpt-6-luna, effort none (code defaults)
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q1_games_creativity --output evidence/q1_games_creativity/new_prompt_plan_v2_run1.json
- Result: accepted, 2 subquestions

**Results**: 
The subquestions stayed neutral, and the plan stated how the vague construct was mapped (openness, creative self-concept, divergent thinking 'as a search term, not substituted').

**Observations and Improvements vs v1 run**:
No regression. Game types (phone, computer, console) still only partly covered ("forms"). 

**Gap selection (step 4b)**
In 4 saved runs (Q1 smoke test, Q1 parser run, Q2 and Q3 adaptive), all 8 gaps from
non-relevant papers were in Q1. They mostly said the paper studied a different topic
(Internet gaming disorder, general Internet use, bullying, social media). Gaps from
relevant papers named specifically what to change: sample not clearly teenagers; broad
personality traits rather than creative traits. For this reason, only relevant-paper
gaps are passed to the planner. Small sample: only the two Q1 runs requeried.

## Q1 adaptive run, prompt v3 (gap-driven requery)
- Date: 11/12/2026; commit 986dcf4
- Command: PYTHONDONTWRITEBYTECODE=1 python -m agent.main --structured-input --max-iterations 2 --year-from 2015 --year-to 2026 --question "How is digital game engagement associated with creative personality traits among teenagers?" --reports-dir evidence/q1_games_creativity/adaptive_run_v3_attempt2
- Attempt 1 (adaptive_run_v3/): failed at screening, refused by OpenAI's policy check
  (400, "flagged as potentially violating our usage policy"). The state was saved
  (failed_research_state_20261211_230618_358183.json: status failed, draft_report empty)
  and the report text was written separately next to it (.txt, caveat "Execution failed;
  the report may be incomplete"). Cause unknown: the refused request was the first
  screening batch (4 papers; the other 2 were never sent), and it is not clear which
  paper or combination triggered it. The refusal did not repeat in attempt 2.
- API calls / tokens: 11 / 17,393 (above the 15,000 default)
- Cost: not recorded (the adaptive agent logged costs only from commit dcc7118)
- Result: operational_limit_reached (before the step 5 split; the iteration limit stopped it, 2 of 2); coverage subq1: 1, subq2: 1
- Runtime: 33.4 s (attempt 1 failed; not recorded)

**Results**:
One requery, logged in revision_log. 
- subq1 had no relevant paper, therefore no gaps and reasoning stated "No gaps were supplied". 
It focused on a measurement aspect (validated scales, psychometric survey). 
- subq2 got two gaps from the Internet gaming disorder (IGD) review. The reasoning named the gap and added variation terms (dose response, genre, play style). 

**Observations**:
Gaps were passed, logged and named in the reasoning, and no gap wording was copied into a query.
However, coverage was still not reached.
Internet gaming disorder paper (IGD) provided a "different topic" gap (IGD, not creativity). The useful gaps (not teenagers; broad personality rather than creative traits) came from the HEXACO paper, which was only retrieved in iteration 2, so no requery used them. 
Overall, the gap use is traceable, but one requery in one run is not enough to show that gaps improve coverage.

## Q1 baseline Crossref DOI check
- Date: 14/12/2026; commit 967558d (run results committed in 3c1eec0)
- Command: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.check_baseline_dois --state evidence/q1_games_creativity/baseline_run/state.json --output evidence/q1_games_creativity/baseline_doi_check.json
- Source: the 8 selected publications of baseline_run (gpt-4o-mini); public pool, no contact email; no OpenAI or OpenAlex calls
- Result: 8 of 8 checked DOIs have a Crossref record; no Crossref record 0; lookup errors 0; without a DOI 0

**Observations**:
A reference check only: it mostly confirms that the DOIs OpenAlex supplies have Crossref records, not that the sources are relevant or of good quality.

## Q1 comparison run (adaptive v3 vs baseline), with DOI checks and estimated costs
- Date: 14/12/2026; commit dd414d1 (run committed in fb67b40)
- Command: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.run_comparison --question "How is digital game engagement associated with creative personality traits among teenagers?" --output-dir evidence/q1_games_creativity/comparison_run --year-from 2015 --year-to 2026 --max-iterations 2 --max-tokens 30000 --baseline-max-results-per-query 12 --check-dois --input-usd-per-million 0.10 --output-usd-per-million 0.50 --retrieval-usd-per-call 0
- Baseline DOI check afterwards: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.check_baseline_dois --state evidence/q1_games_creativity/comparison_run/baseline/state.json --output evidence/q1_games_creativity/comparison_run/baseline_doi_check.json
- Model: gpt-6-luna, reasoning effort none, temperature 0 (both systems)
- Rates: OpenAI pricing page (OpenAI, n.d.d), rate recorded on 14/12/2026; OpenAlex treated as free (retrieval $0)
- Both systems: same question and year range, 20 API calls and 30,000 tokens each
- Adaptive: 2 iterations, structured input, 3 results per query. Baseline: one query (the question), 12 results, first 8 selected

**Results**:

| | Adaptive | Baseline |
|---|---|---|
| Status | iteration_limit_reached (2 of 2) | completed |
| Papers | 9 retrieved, 4 relevant | 12 retrieved, 8 selected |
| Coverage | subq1: 3, subq2: 1 (not met) | n/a |
| Evidence sufficient (model's own verdict) | False | False |
| API calls (retrieval) | 10 (4) | 2 (1) |
| Tokens (input / output) | 16,479 (12,719 / 3,760) | 3,760 (3,268 / 492) |
| Estimated cost | $0.0032 | $0.0006 |
| Runtime | 36.5 s | 5.6 s |
| DOIs with a Crossref record | 3 of 3 checked; 1 of 4 cited papers has no DOI | 8 of 8 checked; 0 without DOI |

- Requery (one call, both subquestions targeted): before it, subq1 had 1 relevant paper and subq2 had 0 (both below 2); subq1 received gaps, which come only from relevant papers; subq2 received none, and its initial query returned 0 results. In the next round: subq1: 3, subq2: 1. Since each paper is screened once and there were no duplicates, the 3 additional relevant papers came from the requery queries.
- Gaps reported: subq1's gaps: no teenage association reported; engagement and traits not operationalised. The new subq1 query adds trait scales and a psychometric correlational design. subq2 had no gaps; its new query (dose response, genre, openness, creative self-concept) came from the planner's reasoning.
- One paper is cited by both systems (10.3389/fpsyg.2020.01831).
- The adaptive output tokens and the baseline total are both 3,760 by coincidence. Each matches its own per-call breakdown.

**Observations**:
- Single sample, indicative only. With the same settings as the v3 run (except --max-tokens), the adaptive agent retrieved 9 papers instead of 12: the plans differed, so the retrieved sets differed. Whether OpenAlex varies for identical queries was not tested.
- subq1 reached the threshold after the requery. The new queries also dropped the exact-phrase quotes, so one run cannot separate following the gap from a wider search.
- The initial subq2 query chained several exact-phrase quotes and returned 0 results, and the v3 planner prompt does not prevent this. 
- Planner queries with several exact-phrase quotes can return nothing. Therefore, a prompt rule against chaining quoted phrases could be tested as a future improvement.
- Retrieval volume was comparable (9 against 12), but the evidence used differs: 4 screened-relevant papers against the baseline's first 8 selected. 
- Costs: The adaptive agent used about 4.4 times the tokens and 5.5 times the estimated cost of the baseline. Both agents judged the evidence insufficient.
- The DOI counts are not directly comparable. The adaptive count covers its 4 screened-relevant papers, the baseline count its first 8 selected, so the denominators differ.


## Q1 repeat comparison runs (runs 2–4)
- Date: 16/12/2026; commit c44a848
- Command: as for the Q1 comparison run, with --output-dir evidence/q1_games_creativity/repeat_runs/run2 (run3, run4); baseline DOI check run afterwards for each folder.
- Goal: more evidence on the requery, with the same settings as the Q1 comparison run (which counts as run 1). All three runs completed, with no failed attempts.

**Results**:

| | Run 1 (comparison_run) | Run 2 | Run 3 | Run 4 |
|---|---|---|---|---|
| Adaptive status | iteration_limit_reached | iteration_limit_reached | iteration_limit_reached | coverage_met (round 2) |
| Requery targets | subq1, subq2 | subq2 | subq1, subq2 | subq2 |
| Gaps passed | subq1 only (2) | none | subq1 only (2) | subq2 (2) |
| New relevant papers from the requery | 3 (subq1 2, subq2 1) | 1 (subq2) | 0 | 0 |
| Papers retrieved / relevant | 9 / 4 | 9 / 4 | 11 / 1 | 8 / 3 |
| Coverage (subq1, subq2) | 3, 1 | 3, 1 | 1, 0 | 2, 2 |
| API calls (retrieval) | 10 (4) | 9 (3) | 11 (4) | 9 (3) |
| Adaptive tokens / estimated cost | 16,479 / $0.0032 | 14,644 / $0.0026 | 15,933 / $0.0029 | 13,781 / $0.0027 |
| Baseline tokens / estimated cost | 3,760 / $0.0006 | 3,889 / $0.0006 | 4,109 / $0.0007 | 4,022 / $0.0007 |
| Adaptive runtime | 36.5 s | 33.1 s | 33.7 s | 33.1 s |
| Baseline runtime | 5.6 s | 6.6 s | 8.4 s | 7.6 s |
| Evidence sufficient (adaptive / baseline) | False / False | False / False | False / False | False / False |
| Adaptive DOIs with a Crossref record | 3 of 3 (1 without DOI) | 3 of 4 | 1 of 1 | 3 of 3 |
| Baseline DOIs with a Crossref record | 8 of 8 | 8 of 8 | 8 of 8 | 8 of 8 |

- Run 4 met coverage without a new relevant paper: round 2 found a paper already counted for subq1 again, and it was then also counted for subq2.
- In run 2, one DOI had no Crossref record (10.17605/osf.io/gxafn). It is an OSF DOI registered with DataCite, not Crossref, so this does not mean it is wrong.
- In all four runs the baseline retrieved the same 12 papers in the same order and sent the model the same request. Only the model's answer varied, and with it the report text.

**Observations**:
- The requery ran in every run but found new relevant papers only in runs 1 and 2. Coverage was met only once (run 4), by counting an existing paper for a second subquestion.
- Targets that received gaps did not do better than targets without gaps, so four runs cannot show whether gaps help.
- The plan was different in every run, while the baseline's identical query returned the same papers each time. The differing plans are the likely reason the results varied. As seen in the baseline, the model's output can also vary with the same input, and one paper was scored 2 in run 1 but 3 in runs 2 and 4.
- Both systems judged the evidence insufficient in every run, including run 4, where coverage was met.

## Q1 blinded paper labelling (comparison run 1)
- Date: built 19/12/2026, labelled 20/12/2026
- Commit: 6754b93 (builder script); evidence c237eb5
- Command: PYTHONDONTWRITEBYTECODE=1 python -m evaluation.build_scoring_workbook (random seed, recorded only in key.json)
- Pool: All 20 papers retrieved in run 1: adaptive 9, baseline 12 (8 selected, 4 excluded), 1 in both
- Output files: evidence/q1_games_creativity/paper_labelling/ (blank and scored workbook, scoring.csv, key.json)

**Method**: 20 papers were shuffled into P01–P20 and shown with title and abstract only, without the paper IDs or the screening judge's scores. Each paper was labelled 1–4 against the overall research question, on the same scale the judge uses, or NA where there was no real abstract. The key was opened only after the scored files were saved.

**Results**:
- My labels for all 20 papers: 4 × 1, 7 × 2, 5 × 3, 1 × 4, 3 × NA. The three NA papers are the identical forum descriptions selected by the baseline.
- Only the adaptive run scores papers (the baseline does not screen), so my labels can be compared with the judge on its 9 papers only. 6 papers have the same label as the judge's score; for the other 3 (P05, P14, P20) my label was one point higher.
- Relevant papers (labelled or scored 3 or 4):

| Papers | Relevant (my labels) | Relevant (judge's scores) |
|---|---|---|
| Adaptive run, 9 retrieved | 5 | 4 |
| Baseline, 8 used in its report | 1 | not scored |
| Baseline, all 12 retrieved | 2 | not scored |

The one relevant paper in the baseline's report is the HEXACO paper, which both systems found. The second relevant baseline paper was among the 4 it retrieved but left out of its report.

**Observations and limitations**:
- My labels largely agree with the screening judge (precision 1.00, recall 0.80, F1 0.89, MAE 0.33; n = 9).
- Every paper the adaptive report cites (4) is one I labelled relevant. Of the 8 the baseline report cites, 1 is.
- 3 of the 5 relevant adaptive papers came from the requery.
- Retrieval (my labels, 3–4 relevant, NA left out): baseline precision 0.22, recall 0.33, F1 0.27; adaptive 0.56, 0.83, 0.67; pool 6 relevant.
- The labelling was only partially blinded, as I had already read some of the papers while writing earlier notes. It is also one run, 20 papers and one human rater.

## Q1 report rubric (comparison run 1)

- Date: 20/12/2026
- Reports: `comparison_run/baseline/report.md` and `comparison_run/adaptive/report.txt`
- Output file: `evidence/q1_games_creativity/report_rubric/rubric_scoring.xlsx` (scores and the rubric definitions)

**Method**: The baseline and the adaptive agent report were scored 0–2 on four dimensions with a reason for each score. The definitions were written before scoring. Scoring was unblinded, because the reports differ too much in length and layout to hide which system wrote them. 

**Results**:

| Dimension | Baseline | Adaptive |
|---|---|---|
| Coverage | 1 | 1 |
| Neutrality | 0 | 1 |
| Sufficiency | 2 | 2 |
| Query usefulness | 1 | 2 |
| **Total (of 8)** | **4** | **6** |

**Observations and limitations**:
- Both reports cover gaming and personality but not creative traits in teenagers, and both justify their "insufficient" verdict clearly.
- The adaptive report scored higher on neutrality and query usefulness. Its queries added terms such as divergent thinking and openness, while the baseline searched with the question itself.
- Caveat: small sample, unblinded, one rater, one run, hence results are indicative only.