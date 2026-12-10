## Model smoke test: gpt-6-luna
- Date: 2026-12-09
- Commit: 2536a1f
- Model setting: OPENAI_MODEL=gpt-6-luna in local .env (not committed); code default unchanged (gpt-4o-mini)
- Purpose: Checking whether the agent runs on a newer model before gpt-4o-mini is shut down on 14 January 2027 (OpenAI, n.d.b, accessed 9 December 2026)
- Command (planner only): python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q1_games_creativity --output evidence/smoke_test_gpt6luna/planner_output.json
- Result status: service_error (BadRequestError), no plan produced
- Error message (from a direct planner call, same request): "Error code: 400 - Unsupported parameter: 'temperature' is not supported with this model."
- Tokens / cost: request rejected, no tokens were used
- Output file: evidence/smoke_test_gpt6luna/planner_output.json

**Notes:** gpt-6-luna smoke test failed. The model exists, but it rejects the temperature setting. 
The model was tested on question: Q1, "How is digital game engagement associated with creative personality traits among teenagers?" (see evidence/requests.md)

## Model smoke retest gpt-6-luna: Reasoning effort is set to "none"

## Q1 planner-only
- Date: 2026-12-10
- Commit: 525e396
- Settings: OPENAI_MODEL=gpt-6-luna and OPENAI_REASONING_EFFORT=none, temperature=0 still sent
- Purpose: Checking whether gpt-6-luna accepts temperature 0 when reasoning effort is set to "none"
- Command (planner checl only): python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q1_games_creativity --output evidence/smoke_test_gpt6luna/planner_output_effort_none.json
- Result status: accepted, gpt-6-luna accepted temperature 0
- Tokens / cost: not recorded by the planner evaluation script, one gpt-6-luna call
- Output file: evidence/smoke_test_gpt6luna/planner_output_effort_none.json

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers?"
**Plan generated**: 2 subquestions
**Comparison**: Comparing gpt-6-luna with the gpt-4o-mini old-prompt plan for Q1, the wording appears more neutral for the new model ("What associations have been reported" instead of "influence the development of"). Moreover, subq2 covers this time how engagement is measured, and the queries add synonyms ("adolescents", "video game play"), while the reasoning explains why the scope is kept. However, no specific creative traits are mentioned. 
**Settings**: This is a single run that changed both the model and the reasoning setting. Only the planner was tested. Evaluation runs stay on gpt-4o-mini. 

## Q2 planner-only
- Date: 2026-12-10
- Commit: 525e396
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q2_language_apps --output evidence/smoke_test_gpt6luna/q2_planner_effort_none.json
- Tokens / cost: not recorded by the planner, one gpt-6-luna call
- Result: accepted
- Output file: evidence/smoke_test_gpt6luna/q2_planner_effort_none.json

**Question Q2:** "How is the use of language learning apps such as Duolingo associated with language learning outcomes?"
**Plan generated**: 2 subquestions
**Comparison**: Comparing gpt-6-luna with the gpt-4o-mini old-prompt plan for Q2 question, subquestion concern associations between app use and outcomes, and how studies measure app use and outcomes provoiding more relevant angles. There is also less Duolingo-focused (queries add "language learning apps" and "mobile-assisted language learning") and neutral ("What associations have studies found"), as opposed to earlier "successful" or "contribute most significantly". Learner groups and specific skills (vocabulary, listening, speaking) are still not covered. 

## Q3 planner-only
- Date: 2026-12-10
- Commit: 525e396
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q3_household_waste --output evidence/smoke_test_gpt6luna/q3_planner_effort_none.json
- Tokens / cost: not recorded by the planner, one gpt-6-luna call
- Result: accepted
- Output file: evidence/smoke_test_gpt6luna/q3_planner_effort_none.json

**Question Q3:** "How can households reduce food waste and single-use plastics without driving up grocery costs?"
**Plan generated**: 2 subquestions
**Comparison**: Comparing gpt-6-luna with the gpt-4o-mini old-prompt plan for Q3 question, the subquestions concern costs reduction goal ("while keeping grocery costs from increasing"). 
This cost constraint is is also a art of both subquestions rather than a separate cost question, and plastics are no longer limited to grocery shopping. However, interactions between the two goals and potential trade-off are not mentioned, and the assumption on cost-neutral practices remains.


## Q1 full adaptive run
- Date: 2026-12-10
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m agent.main --structured-input --max-iterations 2 --year-from 2015 --year-to 2026 --question "How is digital game engagement associated with creative personality traits among teenagers?" --reports-dir evidence/smoke_test_gpt6luna/q1_adaptive_run
- Rates: input $0.10 / output $0.50 per 1M tokens (OpenAI, n.d.b)
- Cost estimate: Cost range $0.0013-$0.0067 
- API calls / tokens: 9 / 13,321 (limit 15,000)
- Result: finished, status operational_limit_reached (iteration limit, 2 of 2), subq1 unresolved
- Output files: evidence/smoke_test_gpt6luna/q1_adaptive_run/research_state_20261210_094909_647338.json and human_review_20261210_094909_647338.csv; literature report in reports/literature_report_20261210_094909.txt

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers?"
**Evidence found**: 8 publications
**Results**:
One requery ran for subq1 added "correlational study", but resulted in one relevant paper, while subq2 had 3 relevant papers. Most papers center around gaming disorder, general personality, streaming or mindfulness but none coveres on creative traits. Also, there is a record duplication that was not merged. The title is the same "Does video game playing stimulate mindfulness?" but it has different OpenAlex IDs (W7117548651, W7118985357) linking to different publication pages. 
**Comparison**: The assessment judge concluded that evidence is insufficient "none of the abstracts reports the requested association", which is consistent with gpt-4o-mini Q1 baseline.

## Q1 baseline run
- Date: 2026-12-10
- Commit: 525e396
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m agent.baseline --question "How is digital game engagement associated with creative personality traits among teenagers?" --output-dir evidence/smoke_test_gpt6luna/q1_baseline_run --year-from 2015 --year-to 2026 --input-usd-per-million 0.10 --output-usd-per-million 0.50
- Rates: input $0.10 / output $0.50 per 1M tokens (OpenAI, n.d.b)
- Calls / tokens: 2 (1 retrieval, 1 synthesis) / 3,268 in, 678 out
- Cost estimate: $0.00067 (LLM only, total null, no retrieval rate given)
- Result: completed
- Stages exercised: OpenAlex retrieval, synthesis (Responses API)
- Output folder: evidence/smoke_test_gpt6luna/q1_baseline_run/

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers?"
**Evidence found**: 8 publications
**Results**: gpt-6-luna is more specific in naming the missing aspects such as no teenage sample, no creativity measures. It also labels the addiction study as "not the requested outcome" vs focusing wrongly on addiction. It also warns that the eSports survey does not show causation.
**Comparison**: The same 8 selected papers were retrieved as in the gpt-4o-mini Q1 baseline results. The input tokens are also almost identical (3,268 vs 3,270), so the differences come from the model itself and reasoning setting only. The evidence was judged as insufficient on both cases.

## Q1 adaptive run with input parser
- Date: 2026-12-10
- Commit: 525e396
- Parser output printed in terminal only:
Interpreted research request: "research_question": "How is digital game engagement associated with creative personality traits among teenagers?", "min_citations": 0, "year_from": 2015, "year_to": 2026
- Command: OPENAI_MODEL=gpt-6-luna OPENAI_REASONING_EFFORT=none PYTHONDONTWRITEBYTECODE=1 python -m agent.main --max-iterations 2 --question "How is digital game engagement associated with creative personality traits among teenagers? Only publications from 2015 to 2026." --reports-dir evidence/smoke_test_gpt6luna/q1_parser_run
- API calls / tokens: 9 / 13,757 recorded; the input parser call is not counted in the state, so 10 calls in total
- Cost estimate: $0.0014–$0.0069 (only total tokens recorded, parser call excluded)
- Result: status coverage_met after 2 iterations: coverage subq1: 3, subq2: 2
- Output files: evidence/smoke_test_gpt6luna/q1_parser_run/research_state_20261210_111844_296262.json and human_review_20261210_111844_296262.csv

**Question Q1:** "How is digital game engagement associated with creative personality traits among teenagers? Only publications from 2015 to 2026."
**Evidence found**: 8 publications from 2018–2023.
**Results**: The parser separated the year range from the question. The planner received the same question as in the structured-input run, however, it generated different subquestions and queries. 
Interestingly, the new model did not provide the same plan twice. Only 4 of 8 publications overlap with that run. There are 3 qualified claims focused on broad personality traits in teenage samples (aged 16–19 and 12–17) and gaps stating that no study measures creative personality directly.
**Comparison**: The evidence was still insufficient.
