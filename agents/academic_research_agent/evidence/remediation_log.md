# Remediation log

| Date | Issue | Fix | Retest result |
|---|---|---|---|
| 2026-12-08 | Baseline test run: the documented command `python -m pytest -q tests` stops with 9 collection errors. `agent/baseline_report.py:10` imports `agents.academic_research_agent.agent.fixed_search`, which only resolves when the repository root is on the import path; all other modules use `agent.*`. Not caused by missing API keys or environment variables. | Not fixed yet (baseline preparation only). | With `PYTHONPATH` set to the repository root and no code changed: 325 passed, 0 failed. See `evidence/baseline_test_output.txt`. |
