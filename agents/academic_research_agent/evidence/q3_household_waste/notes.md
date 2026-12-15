# Run notes

# Original model: gpt-4o-mini

## Old-prompt plan run on gpt-4o-mini
- Date: 9/12/2026
- Commit: 70cbfd1
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q3_household_waste --output evidence/q3_household_waste/old_prompt_plan.json
- Result status (accepted / rejected): accepted
- Tokens / cost: not recorded by the planner evaluation script; one gpt-4o-mini call

Notes: The initial planner generated 3 subquestions.
Overall, a solid basis. The questions are distinct and useful and capture the important aspects of the research question. They cover reduction goals and cost but not the dynamic between them. There is no drift into recycling or policy. The assumption is also cost-neutral ("ensuring that the solutions do not lead to increased grocery costs"), which is the end goal. One subquestion, however, narrows the plastic scope to grocery shopping, not a failure itself but where the highest costs are allocated.
Each query is just the subquestion turned into search words, and the reasoning repeats the subquestions rather than justifying the choices. 

Q3 cost-neutral assumption, drift to one topic.

## Baseline run on gpt-4o-mini
- Date: 9/12/2026
- Commit: d8678fb
- Command (all flags): python -m agent.baseline --question "How can households reduce food waste and single-use plastics without driving up grocery costs?" --output-dir evidence/q3_household_waste/baseline_run --year-from 2015 --year-to 2026 --input-usd-per-million 0.15 --output-usd-per-million 0.60
- Stop status: completed
- API calls / retrieval calls: 2 / 1
- Input / output tokens: 3,294 / 568 (usage complete)
- Estimated cost: LLM $0.00083; retrieval and total not computed (OpenAlex is free)
- Price rates used and source: $0.15 / $0.60 per 1M input / output tokens (OpenAI, n.d.b, accessed 9 December 2026)
- Runtime: 11.7 s
- Verification: mechanical checks passed; claim support not checked, human review required

Notes: 20 publications found, 8 were selected: 
- 4 are at household or consumer level (barriers to household food waste reduction, consumer food waste technologies, kitchen caddies, household food waste and packaging behaviour). 
- 4 are at industry, marketing or policy level (packaging industry plastic waste, the EU single-use plastics directive in Poland, digital marketing to reduce plastics, policy approaches to plastic waste). 
- None addresses grocery costs directly. 
The synthesis judged the evidence insufficient and stating that further research is needed on solutions "that do not increase grocery costs". 
5 claims, 2 evidence gaps, 2 limitations, 0 contradictions.

Baseline: evidence insufficient, cost aspect is missing, half the papers drift to industry and policy

# New Model: gpt-6-luna, reasoning effort none

## Baseline run NEW MODEL gpt-6-luna, reasoning effort none
- Date: 10/12/2026
- Commit: 1d025d3
- Command (all flags): python -m agent.baseline --question "How can households reduce food waste and single-use plastics without driving up grocery costs?" --output-dir evidence/q3_household_waste/baseline_run_gpt6luna --year-from 2015 --year-to 2026 --input-usd-per-million 0.10 --output-usd-per-million 0.50
- Stop status: completed
- API calls / retrieval calls: 2 / 1
- Input / output tokens: 3,292 / 1,052 (usage complete)
- Price rates used and source: $0.10 / $0.50 per 1M input / output tokens (OpenAI, n.d.b)
- Estimated cost: LLM $0.00086; retrieval and total not computed (OpenAlex is free)
- Runtime: 8.8 s

**Evidence found**: The same 8 papers were selected as in the gpt-4o-mini baseline (3,292 vs 3,294 input tokens).
**Results**: gpt-6-luna names the missing aspects such as no abstract evaluates household strategies for both goals while measuring grocery costs, and none compares the cost of reusable and single-use options. It also flags one abstract as containing no findings (green and digital technologies). The policy paper is used for bans and market instruments, not household practice. 4 claims, 3 evidence gaps, 3 limitations, 2 recommendations. 
**Comparison**: Both models judged the evidence insufficient. Output about 1.9 times longer than gpt-4o-mini (1,052 vs 568 tokens).

**Observations**: Baseline gpt-6-luna: evidence insufficient, cost gap named explicitly, the paper sample still drifts to industry and policy

## Adaptive run: gpt-6-luna
- Date: 10/12/2026
- Commit: 1d025d3
- Model: gpt-6-luna, reasoning effort none (code defaults; not recorded in the state file)
- Command: python -m agent.main --structured-input --max-iterations 2 --year-from 2015 --year-to 2026 --question "How can households reduce food waste and single-use plastics without driving up grocery costs?" --reports-dir evidence/q3_household_waste/adaptive_run_gpt6luna
- Stop status: coverage_met after iteration 1 (no requery needed)
- API calls / tokens: 6 / 10,526 (limit 15,000)
- Estimated cost: not computed by the adaptive agent; at $0.10 / $0.50 between $0.0011 and $0.0053 (only total tokens recorded)
- Runtime: 21.6 s
- Output files: research_state_20261210_140630_289324.json, human_review_20261210_140630_289324.csv

**Results**: 2 subquestions, one per goal, each with the cost condition built in ("while keeping grocery costs from increasing"). The plan differs from the Q3 planner-only run with the same settings.

**Evidence found**: 6 publications, 2022–2024, related to household, consumption, and reusable-packaging review. Less drift to industry and policy than in the baseline. 3 of 3 screened relevant for each subquestion. Supported by data on proactive food management, a smart-fridge proposal, plastic-free shopping interviews, and a Canadian survey showing interest in reusable bulk products but little willingness to pay more.

**Inconsistency:** the assessment marks the evidence sufficient, but its own text says the abstracts do not establish the cost condition, and all 3 gaps say no study measures actual grocery costs. 5 claims, 3 evidence gaps, 4 limitations, 2 recommendations.

**Comparison:** The baseline calls the same question insufficient

**Observations**: Adaptive gpt-6-luna: "sufficient" conflicts with its own gaps

## New-prompt plan with gpt-6-luna (run 1 and 2)
- Date: 11/12/2026
- Commit: b230c76
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q3_household_waste --output evidence/q3_household_waste/new_prompt_plan_run1.json (run2: same, output new_prompt_plan_run2.json)
- Result: both accepted, 2 subquestions each (old prompt: 3); subquestions and queries identical across runs

**Results**: 
- Each subquestion covered one waste stream (plastic use and food waste) and these were not combined
- Queries add household practice terms (meal planning, food storage, leftovers, reusable packaging, bulk purchasing) and cost terms. There is no drift to recycling or policy.

**Observations and Improvements**: 
- Queries rewording and repeated reasoning was corrected.
- Cost-neutral assumption is not corrected. Both subquestions state "while keeping grocery costs from increasing", but the reasoning says the queries "allow cost increases, decreases, or no change". 
- There is also no interaction between the goals.

## New-prompt plan with gpt-6-luna: Retest after prompt refinement (v2 run)
- Date: 11/12/2026; commit b227401
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q3_household_waste --output evidence/q3_household_waste/new_prompt_plan_v2_run1.json (run2: new_prompt_plan_v2_run2.json)
- Result: both accepted, 2 subquestions each

**Results**: 
Cost is now examined ("what effects do they have on grocery costs"; "whether costs rise, remain stable, or fall"). subq2 covers how the strategies interact or trade off.

**Observations and Improvements**: 
- cost-neutral assumption is corrected. Interacting goals are covered by their effect on costs. 
- Food waste and plastics combined in one subquestion, with the interaction as a separate subquestion, as intended.
- Run 2: the combined subquestion's query has only food-waste terms (meal planning, food storage, leftovers), so plastic reduction is searched only through the interaction query.
- Life-cycle term may drift toward environmental-impact studies (to be checked in the full run).
- Plans differ between runs (v1 subquestions and queries were identical twice).

## Q3 baseline Crossref DOI check
- Date: 14/12/2026; commit 967558d (run results committed in 3c1eec0)
- Command: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.check_baseline_dois --state evidence/q3_household_waste/baseline_run_gpt6luna/state.json --output evidence/q3_household_waste/baseline_doi_check.json
- Source: the 8 selected publications of baseline_run_gpt6luna; baseline_run (gpt-4o-mini) selected the same DOIs, so the result applies to both. Public pool, no contact email; no OpenAI or OpenAlex calls
- Result: 4 of 4 checked DOIs have a Crossref record; 4 of the 8 selected publications have no DOI and could not be checked; no Crossref record 0; lookup errors 0

**Observations**:
Half of the selected publications (4 of 8) have no DOI in their OpenAlex record, so they could not be checked. A reference check only: it mostly confirms that the DOIs OpenAlex supplies have Crossref records, not that the sources are relevant or of good quality.


## Q3 comparison run (adaptive v3 vs baseline), with DOI checks and estimated costs
- Date: 15/12/2026; commit dd414d1 (run committed in 5956110)
- Command: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.run_comparison --question "How can households reduce food waste and single-use plastics without driving up grocery costs?" --output-dir evidence/q3_household_waste/comparison_run --year-from 2015 --year-to 2026 --max-iterations 2 --max-tokens 30000 --baseline-max-results-per-query 12 --check-dois --input-usd-per-million 0.10 --output-usd-per-million 0.50 --retrieval-usd-per-call 0
- Baseline DOI check afterwards: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.check_baseline_dois --state evidence/q3_household_waste/comparison_run/baseline/state.json --output evidence/q3_household_waste/comparison_run/baseline_doi_check.json
- Rates: same as the Q1 comparison run (OpenAI pricing page, OpenAI n.d.d, recorded on 14/12/2026); OpenAlex treated as free (retrieval $0)
- Both systems: same question and year range, 20 API calls and 30,000 tokens each
- Adaptive: 2 iterations allowed, structured input, 3 results per query. Baseline: one query (the question), 12 results, first 8 selected

**Results**:

| | Adaptive | Baseline |
|---|---|---|
| Status | coverage_met (round 1 of 2) | completed |
| Papers | 6 retrieved, 5 relevant | 12 retrieved, 8 selected |
| Coverage | subq1: 3, subq2: 2 (met) | n/a |
| Evidence sufficient (model's own verdict) | False | False |
| API calls (retrieval) | 6 (2) | 2 (1) |
| Tokens (input / output) | 11,479 (8,616 / 2,863) | 4,478 (3,595 / 883) |
| Estimated cost | $0.0023 | $0.0008 |
| DOIs with a Crossref record | 5 of 5 checked; 0 without DOI | 4 of 5 checked; 3 of the 8 selected have no DOI and could not be checked; no Crossref record 1 |

- No requery: coverage was met after the first round (two queries, 3 results each, no duplicates, 5 of 6 relevant), so the revision log is empty.
- The plan follows the v2 structure: subq1 covers food waste and plastics together. subq2 covers how they interact or trade off.
- No paper is cited by both systems.
- The baseline DOI with no Crossref record is 10.15781/t21n7z35x. 

**Observations**:
- This run gives no evidence on the gap-driven requery: the second round was never used.
- The life-cycle term flagged after the v2 retest appears in the subq2 query but does not suggest drift toward environmental studies (plastic packaging coherence, household sustainability trade-offs, packaging trends).
- Retrieved evidence: 6 papers against the baseline's 12. The adaptive agent stopped after one round; the evidence used is 5 screened-relevant papers against the baseline's first 8 selected. 
- Costs: the adaptive agent used about 2.6 times the tokens and 2.9 times the estimated cost of the baseline. Both agents judged the evidence insufficient.
- The DOI counts are not directly comparable: the adaptive count covers its screened-relevant papers.

