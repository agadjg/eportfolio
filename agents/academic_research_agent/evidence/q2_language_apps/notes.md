# Run notes

# Original model: gpt-4o-mini, OPENAI_REASONING_EFFORT=off

## Old-prompt plan run on gpt-4o-mini
- Date: 9/12/2026
- Commit: 70cbfd1
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q2_language_apps --output evidence/q2_language_apps/old_prompt_plan.json 
- Result status (accepted / rejected): accepted
- Tokens / cost: not recorded by the planner evaluation script; one gpt-4o-mini call

**Notes:** The initial planner generated 3 subquestions.
Overall, a good basis. The questions are distinct and useful and capture the important aspects of the research question. However, they are narrowing to Duolingo only, as predicted. Other apps and mobile-assisted language learning terms do not appear. Does not cover learner groups and specific skills such as vocabulary, listening or speaking. Also, engagement is used as a cause of proficiency, but it is not an outcome. Positive bias: "successful language learning outcomes" and "contribute most significantly" assume the app works.
Each query is just the subquestion turned into search words, and the reasoning repeats the subquestions rather than justifying the choices. Plan lean positive. 

**Observations**: Q2 Duolingo-only and positive assumption confirmed.

## Baseline run on gpt-4o-mini
- Date: 9/12/2026
- Commit: d8678fb
- Command (all flags): python -m agent.baseline --question "How is the use of language learning apps such as Duolingo associated with language learning outcomes?" --output-dir evidence/q2_language_apps/baseline_run --year-from 2015 --year-to 2026 --input-usd-per-million 0.15 --output-usd-per-million 0.60
- Stop status: completed
- API calls / retrieval calls: 2 / 1
- Input / output tokens: 3,049 / 540 (usage complete)
- Price rates used and source: $0.15 / $0.60 per 1M input / output tokens (OpenAI, n.d.b, accessed 9 December 2026)
- Estimated cost: LLM $0.00078; retrieval and total not computed (OpenAlex is free)
- Runtime: 13.1 s

**Notes:** 20 publications found, 8 were selected. All 8 papers are related to the language learning apps. 
5 centre on Duolingo, 1 compares Babbel, Memrise and Duolingo, and 1 evaluates language apps in general. However, one is Duolingo's spaced repetition model (an algorithm paper) and one reports a negative case (gamification misuse). 
The synthesis judged the evidence sufficient, concluding the apps are "associated with positive language learning outcomes, particularly in terms of engagement, proficiency, and learner autonomy". 5 claims, 2 evidence gaps, 2 limitations, 0 contradictions.

**Observations**: Baseline: evidence judged sufficient, leans positive and counts engagement and autonomy as outcomes.

# New model: gpt-6-luna, reasoning effort none

## Baseline run NEW MODEL gpt-6-luna
- Date: 10/12/2026
- Commit: 1d025d3
- Command (all flags): python -m agent.baseline --question "How is the use of language learning apps such as Duolingo associated with language learning outcomes?" --output-dir evidence/q2_language_apps/baseline_run_gpt6luna --year-from 2015 --year-to 2026 --input-usd-per-million 0.10 --output-usd-per-million 0.50
- Stop status: completed
- API calls / retrieval calls: 2 / 1
- Input / output tokens: 3,047 / 1,349 (usage complete)
- Price rates used and source: $0.10 / $0.50 per 1M input / output tokens (OpenAI, n.d.b)
- Estimated cost: LLM $0.00098, retrieval and total not computed (OpenAlex is free)
- Runtime: 12.7 s

**Evidence found**: The same 8 papers were selected as in the gpt-4o-mini baseline, and input tokens are almost identical (3,047 vs 3,049).
**Results**: gpt-6-luna gives a more qualified answer: favourable outcomes are reported in some studies, real-life interaction matters, and gamification can distract. It states limitation of the abstracts to conclude that Duolingo use generally improves learning. It also separates the outcomes from non-outcomes. The earlier mentioned  spaced-repetition paper is treated as a model and engagement study, and the app-evaluation paper as design, not learner outcomes.
**Comparison**: Both models judged the evidence sufficient. gpt-6-luna: 5 claims, 3 evidence gaps, 4 limitations, 3 recommendations (gpt-4o-mini: 5, 2, 2, 0).

**Observations**: Overall, gpt-6-luna has sufficient and qualified evidence. The initial favarouble result and engagement-as-outcome was not repeated in this round in comparison to gpt-40-mini. 



## Adaptive run on gpt-6-luna
- Date: 10/12/2026
- Commit: 1d025d3
- Command: python -m agent.main --structured-input --max-iterations 2 --year-from 2015 --year-to 2026 --question "How is the use of language learning apps such as Duolingo associated with language learning outcomes?" --reports-dir evidence/q2_language_apps/adaptive_run_gpt6luna
- Stop status: coverage_met after iteration 1 (no requery needed)
- API calls / tokens: 6 / 9,920 (limit 15,000)
- Estimated cost: not computed by the adaptive agent; at $0.10 / $0.50 between $0.0010 and $0.0050 (only total tokens recorded)
- Runtime: 21.9 s
- Output files: research_state_20261210_140534_086492.json, human_review_20261210_140534_086492.csv

**Results**: 2 subquestions which reported associations; how studies measure app use and outcomes. Also queries added "mobile assisted language learning" beyond Duolingo. Also, the plan differs from the Q2 planner-only run with the same settings (evidence/smoke_test_gpt6luna/q2_planner_effort_none.json).

**Evidence found**: 6 results, 5 publications, all 2022–2024 and 3 of 3 screened relevant for each subquestion (one paper counted for both subquestions). Direct outcome evidence is one 3-month Duolingo study (48 learners, Spanish) with gains across skills. A 1-year MALL programme measured attitudes and self-regulation, and a qualitative study reports gamification misuse. The assessment was judged as sufficient with a qualified answer, stating that it does not establish causal effects and that how app use is measured is poorly reported. 3 claims, 3 evidence gaps, 3 limitations, 2 recommendations.

**Observations**: Adaptive gpt-6-luna: Sufficient evidence with qualifications, more than only Duolingo, however, subquestion 2 regarding measurement is answered mostly by gap.
Note: does "sufficiency" accept unaswered questions?

## New-prompt plan with gpt-6-luna (run 1 and 2)
- Date: 11/12/2026; commit: b230c76
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q2_language_apps --output evidence/q2_language_apps/new_prompt_plan_run1.json (run2: same, output new_prompt_plan_run2.json)
- Result: both accepted, 2 subquestions each (old prompt: 3)

**Results**: 
- Neutral subquestions (associations and how measures and design shape them). 
- Queries use "mobile-assisted language learning" and outcome skills (proficiency, vocabulary, grammar, listening, speaking), and design terms (pretest/posttest, quasi-experimental). The results are similar across the two runs.

**Observations and Improvements**: 
Positive bias was corrected ("successful", "contribute most" do not appear). "outcomes" are mapped to skils. Duolingo narrowing was over-corrected, as it does not apper in any query in either run, although the prompt specifies to keep the example. Learner groups are not covered.

## New-prompt plan with gpt-6-luna: Retest after prompt refinement (v2 run)
- Date: 11/12/2026; commit b227401
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q2_language_apps --output evidence/q2_language_apps/new_prompt_plan_v2_run1.json (run2: new_prompt_plan_v2_run2.json)
- Result: both accepted, 2 subquestions each

**Results**: 
Duolingo is now back in all 4 queries, alongside "language learning apps" and "mobile-assisted language learning". Subquestions say "apps, including Duolingo". Neutral wording is kept and outcomes still mapped to skills.

**Observations and Improvements**: 
Examples is fixed. Learner groups still not covered.

## Q2 baseline Crossref DOI check
- Date: 14/12/2026; commit 967558d (run results committed in 3c1eec0)
- Command: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.check_baseline_dois --state evidence/q2_language_apps/baseline_run_gpt6luna/state.json --output evidence/q2_language_apps/baseline_doi_check.json
- Source: the 8 selected publications of baseline_run_gpt6luna; baseline_run (gpt-4o-mini) selected the same DOIs, so the result applies to both. Public pool, no contact email; no OpenAI or OpenAlex calls
- Result: 7 of 8 checked DOIs have a Crossref record; no Crossref record 1; lookup errors 0; without a DOI 0

**Observations**:
The DOI with no Crossref record is 10.5281/zenodo.24006594, a Zenodo DOI registered with DataCite, so a 404 from Crossref is expected and does not mean the DOI is wrong. A reference check only: it mostly confirms that the DOIs OpenAlex supplies have Crossref records, not that the sources are relevant or of good quality.


## Q2 comparison run (adaptive v3 vs baseline), with DOI checks and estimated costs
- Date: 15/12/2026; commit dd414d1 (run committed in df4486c)
- Command: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.run_comparison --question "How is the use of language learning apps such as Duolingo associated with language learning outcomes?" --output-dir evidence/q2_language_apps/comparison_run --year-from 2015 --year-to 2026 --max-iterations 2 --max-tokens 30000 --baseline-max-results-per-query 12 --check-dois --input-usd-per-million 0.10 --output-usd-per-million 0.50 --retrieval-usd-per-call 0
- Baseline DOI check afterwards: PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m evaluation.check_baseline_dois --state evidence/q2_language_apps/comparison_run/baseline/state.json --output evidence/q2_language_apps/comparison_run/baseline_doi_check.json
- Rates: same as the Q1 comparison run (OpenAI pricing page, OpenAI n.d.d, recorded on 14/12/2026); OpenAlex treated as free (retrieval $0)
- Both systems: same question and year range, 20 API calls and 30,000 tokens each
- Adaptive: 2 iterations allowed, structured input, 3 results per query. Baseline: one query (the question), 12 results, first 8 selected

**Results**:

| | Adaptive | Baseline |
|---|---|---|
| Status | coverage_met (round 1 of 2) | completed |
| Papers | 6 retrieved, 5 relevant | 12 retrieved, 8 selected |
| Coverage | subq1: 3, subq2: 2 (met) | n/a |
| Evidence sufficient (model's own verdict) | True | True |
| API calls (retrieval) | 6 (2) | 2 (1) |
| Tokens (input / output) | 10,934 (8,087 / 2,847) | 3,948 (2,917 / 1,031) |
| Estimated cost | $0.0022 | $0.0008 |
| DOIs with a Crossref record | 5 of 5 checked; 0 without DOI | 7 of 7 checked; 1 of 8 selected has no DOI |

- No requery: coverage was met after the first round (two queries, 3 results each, no duplicates, 5 of 6 relevant), so the revision log is empty.
- Two papers are cited by both agents (10.5430/jct.v13n2p197, 10.20448/edu.v10i1.5488).

**Observations**:
- This run gives no evidence on the gap-driven requery as the second round was never used.
- Retrieved evidence: the adaptive agent retrieved 6 papers stopping after one round while the baseline retrieved 12 papers. The evidence used is 5 screened-relevant papers against the baseline's first 8 selected. 
- The plan's subquestions still do not name learner groups (noted after the v2 planner retest). subq2 asks only what "factors may account for variation".
- Costs: the adaptive agent used about 2.8 times the tokens and 2.8 times the estimated cost of the baseline. Both judged the retrieved evidence sufficient.
- The DOI counts are not directly comparable: the adaptive count covers its screened-relevant papers, the baseline count its first 8 selected, so the denominators differ.

