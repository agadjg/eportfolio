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
- Date: 9/12/2026
- Commit: d8678fb
- Command (all flags): python -m agent.baseline --question "How is the use of language learning apps such as Duolingo associated with language learning outcomes?" --output-dir evidence/q2_language_apps/baseline_run --year-from 2015 --year-to 2026 --input-usd-per-million 0.15 --output-usd-per-million 0.60
- Stop status: completed
- API calls / retrieval calls: 2 / 1
- Input / output tokens: 3,049 / 540 (usage complete)
- Price rates used and source: $0.15 / $0.60 per 1M input / output tokens (OpenAI, n.d.b, accessed 9 December 2026)
- Estimated cost: LLM $0.00078; retrieval and total not computed (OpenAlex is free)
- Runtime: 13.1 s
- Verification: claim support not checked and human review required

Notes: 20 publications found, 8 were selected. All 8 papers are related to the language learning apps. 
5 centre on Duolingo, 1 compares Babbel, Memrise and Duolingo, and 1 evaluates language apps in general. 
However, one is Duolingo's spaced repetition model (an algorithm paper) and one reports a negative case (gamification misuse). 
The synthesis judged the evidence sufficient, concluding the apps are "associated with positive language learning outcomes, particularly in terms of engagement, proficiency, and learner autonomy". 
5 claims, 2 evidence gaps, 2 limitations, 0 contradictions.

Baseline: evidence judged sufficient, leans positive and counts engagement and autonomy as outcomes


## Adaptive run (later)

## New-prompt plan (later)
