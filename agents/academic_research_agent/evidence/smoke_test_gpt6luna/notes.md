## Model smoke test: gpt-6-luna
- Date: 2026-12-09 21:12
- Commit: 2536a1f
- Model setting: OPENAI_MODEL=gpt-6-luna in local .env (not committed); code default unchanged (gpt-4o-mini)
- Purpose: check whether the agent runs on a newer model before gpt-4o-mini is shut down on 14 January 2027
- Command (planner only): python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q1_games_creativity --output evidence/smoke_test_gpt6luna/planner_output.json
- Result status: service_error (BadRequestError), no plan produced
- Error message (from a direct planner call, same request): "Error code: 400 - Unsupported parameter: 'temperature' is not supported with this model."
- Tokens / cost: request rejected, so no tokens were used
- Adaptive run: not attempted; the planner is its first LLM stage and would fail the same way

Notes: The model exists, but it rejects the temperature setting. The agent sends temperature=0 on every LLM call (input parser, planner, screening, assessment, baseline synthesis), so changing OPENAI_MODEL alone is not enough for this model and further code changes would be needed. Removing temperature would make outputs less repeatable, so this is left as a limitation. All evaluation runs stay on gpt-4o-mini. 

gpt-6-luna smoke test: failed, temperature not supported

The model was tested on question: Q1, "How is digital game engagement associated with creative personality traits among teenagers?" (see evidence/requests.md)

Output file: evidence/smoke_test_gpt6luna/planner_output.json
