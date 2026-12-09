# Run notes

## Old-prompt plan
- Date: 9/12/2026
- Commit: 70cbfd1
- Command: python -m evaluation.evaluate_planner --input evidence/planner_cases.json --case q2_language_apps --output evidence/q2_language_apps/old_prompt_plan.json 
- Result status (accepted / rejected): accepted
- Tokens / cost: not recorded by the planner evaluation script; one gpt-4o-mini call

Notes: The initial planner generated 3 subquestions.
Overall, a good basis. The questions are distinct and useful and capture the important aspects of the research question. However, they are narrowing to Duolingo only, as predicted. Other apps and mobile-assisted language learning terms do not appear. Does not cover learner groups and specific skills such as vocabulary, listening or speaking. Also, engagement is used as a cause of proficiency, but it is not an outcome. Positive bias: "successful language learning outcomes" and "contribute most significantly" assume the app works.
Each query is just the subquestion turned into search words, and the reasoning repeats the subquestions rather than justifying the choices. Plan lean positive. 

Q2 Duolingo-only and positive assumption confirmed

## Baseline run
- Date:
- Commit:
- Command (all flags):
- Stop status:
- API calls / retrieval calls:
- Input / output tokens:
- Estimated cost:
- Price rates used and source:

## Adaptive run (later)

## New-prompt plan (later)
