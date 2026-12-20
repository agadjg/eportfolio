"""Planner for preliminary academic literature exploration.

Initial mode creates a fixed set of subquestions, generates search queries,
and maps each query to its target subquestion(s).

Requery mode preserves the original subquestions and generates new,
targeted search queries for undercovered subquestions, maintaining
explicit query-to-subquestion mappings; it also receives, for each target
subquestion, the screening gaps taken from relevant papers (prompt version
individual-v3).

Each mode has its own system prompt (INITIAL_PROMPT, REQUERY_PROMPT), built
from shared sections plus that mode's section; both use the same output schema.

These mappings guide retrieval and support subsequent evidence coverage
assessment.
"""
import json
from typing import Literal

from dotenv import load_dotenv
from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field, create_model, model_validator
from math import isclose

from agent.api_usage import APIUsageTracker
from agent.model_setting import model_name, reasoning_options

load_dotenv()
client = OpenAI()

MIN_SUBQUESTIONS = 2
MAX_SUBQUESTIONS = 4


class Subquestion(BaseModel):
    id: str = Field(pattern=r'^subq[1-9][0-9]*$')
    question: str


class SearchQuery(BaseModel):
    query: str
    subquestion_ids: list[str]


class ResearchPlan(BaseModel):
    research_question: str
    subquestions: list[Subquestion]
    search_queries: list[SearchQuery]
    reasoning: str


class SubquestionDiagnostics(BaseModel):
    """Cumulative unique-publication counts; rates are fractions, not percentages."""
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    subquestion_id: str = Field(min_length=1)
    retrieved_count: int = Field(ge=0, strict=True)
    relevant_count: int = Field(ge=0, strict=True)
    screened_count: int = Field(ge=0, strict=True)
    relevance_rate: float | None = Field(default=None, ge=0, le=1)

    @model_validator(mode='after')
    def consistent_counts(self):
        if not self.relevant_count <= self.screened_count <= self.retrieved_count:
            raise ValueError('Counts must satisfy relevant <= screened <= retrieved.')
        expected = (self.relevant_count / self.retrieved_count
                    if self.retrieved_count and self.screened_count == self.retrieved_count else None)
        if expected is None:
            if self.relevance_rate is not None:
                raise ValueError('Relevance rate must be null for empty or incompletely screened retrievals.')
        elif self.relevance_rate is None or not isclose(self.relevance_rate, expected, abs_tol=1e-9):
            raise ValueError('Relevance rate must equal relevant_count / retrieved_count.')
        return self


class PlannerRequest(BaseModel):
    original_rq: str
    mode: Literal["initial", "requery"]
    targets: list[str] = Field(default_factory=list)
    existing_subquestions: list[Subquestion] = Field(default_factory=list)
    queries_already_run: list[SearchQuery] = Field(default_factory=list)
    target_diagnostics: list[SubquestionDiagnostics] = Field(default_factory=list)
    # Requery saw only counts, so it could not target what the relevant papers lacked; the
    # controller fills this per target from screening gaps. Empty default keeps old requests valid.
    target_gaps: dict[str, list[str]] = Field(default_factory=dict)

    @model_validator(mode='after')
    def validate_diagnostics(self):
        if self.mode == 'initial' and self.target_diagnostics:
            raise ValueError('Initial planning cannot include target diagnostics.')
        if self.mode == 'initial' and self.target_gaps:
            raise ValueError('Initial planning cannot include target gaps.')
        if not set(self.target_gaps) <= set(self.targets):
            raise ValueError('Gaps must be keyed by requery target IDs.')
        ids = [item.subquestion_id for item in self.target_diagnostics]
        if ids and (len(ids) != len(set(ids)) or set(ids) != set(self.targets)):
            raise ValueError('Diagnostics must cover every requery target exactly once.')
        if ids and not set(ids) <= {sq.id for sq in self.existing_subquestions}:
            raise ValueError('Diagnostics reference unknown subquestions.')
        return self


# The first planner prompt produced plans whose queries were the subquestions with words
# deleted and whose reasoning repeated the subquestions; Q1 and Q2 assumed a positive
# association ("successful", "contribute most"), Q2 narrowed "apps such as Duolingo" to
# Duolingo, and Q3 assumed cost-neutral strategies exist (evidence/q*/old_prompt_plan.json
# and notes.md). The sections below address these. Initial and requery mode get separate
# prompts so each call carries only its own mode rules.
_INTRO = """You are a researcher specialising in academic literature. Your task is to plan literature searches for a preliminary exploration of a research question (RQ). This is not a systematic review. The RQ is fixed and must be returned unchanged in every plan."""

_SCOPE = """SCOPE (both modes)
- Before planning, identify the RQ's defining concepts and explicit restrictions
  (population, exposure, outcome, context).
- Keep their meaning and level of detail in every subquestion they apply to. Do not
  drop or weaken a restriction, widen a category or range, or swap a named concept
  for a broader one. Keeping a constraint means examining it, not assuming it is met
  (see NEUTRAL WORDING).
- Exception: if the RQ gives something only as an example ("such as", "for example",
  "including"), the scope is the category, not the example. Include the example term
  itself in at least one query, alongside category terms. Dropping it entirely is as
  much a scope error as making it the only focus. Never make it the only focus of a
  subquestion or query.
- Vary the angle (measurement, mechanisms, comparisons, moderators) only where it
  helps answer the RQ. Do not add outcomes, populations or topics the RQ does not
  contain.
- Before you return, check every subquestion and query against the RQ and fix any
  that drops, weakens or changes a defining concept."""

_NEUTRAL_WORDING = """NEUTRAL WORDING (both modes)
- Ask about associations or effects without assuming a direction or a success.
  Positive, negative, mixed and null findings must all be able to answer a
  subquestion.
- Treat a constraint in the RQ as something to examine, not a condition that is
  already met. Ask what effect each option has on it (improves, stays the same or
  worsens), instead of asking only for options that satisfy it."""

_VAGUE_CONSTRUCTS = """VAGUE CONSTRUCTS (both modes)
- If the RQ uses a broad or ambiguous construct, say in reasoning how you read it
  and which specific terms stand for it. Use those terms in the queries.
- Where one word would narrow the construct, cover it with several terms. Never
  replace a construct with a single narrower word without stating that choice."""

_QUERIES = """QUERIES (both modes)
- Use concise scholarly terminology that works in OpenAlex search.
- A query must not be its subquestion with some words deleted. Each query must add
  search vocabulary the subquestion does not contain, for example established
  terms, measures, study designs or synonyms of key constructs."""

_REASONING = """REASONING (both modes)
- Do not restate the subquestions.
- For each query, name the terms you added and why, and the kind of evidence it is
  meant to retrieve.
- Include any construct mapping from the section above."""

_INITIAL_MODE = """INITIAL MODE
- Create 2 to 4 complementary subquestions. Number them subq1, subq2, ... in order
  with that exact lowercase prefix.
- Use as few as possible to give adequate coverage. Prefer two when more would overlap or widen the scope. Each extra subquestion must add a distinct, necessary facet. Do not pad
 the plan to reach four.
- If the RQ combines two or more goals that could plausibly work against each other,
  include a subquestion on how they interact or trade off. This is part of the RQ, not
  an added topic, and it counts as a distinct, necessary facet.
- Write one search query per subquestion. One query may serve several subquestions.
- For each subquestion, name the part of the RQ it covers that the others do not."""

_REQUERY_MODE = """REQUERY MODE
- Copy all existing subquestions exactly: same ids, wording and order. Do not
  invent, remove or revise subquestions.
- Write exactly one new query for each targeted subquestion id. Shared queries are
  allowed. Map each new query only to the ids in targets that it is meant for.
- Use queries_already_run to choose a materially different strategy. Reordering or
  swapping synonyms is not enough. Change the evidence angle (measurement,
  mechanism, comparison or study design) or the terminology, inside the target's
  existing scope.
- A query need not repeat every restriction word for word, but it must keep the
  defining subject or exposure and the requested outcome. Keep a specifically named
  tool, platform or intervention explicit, unless the RQ gives it only as an example.
  Then apply the exception in SCOPE.
- If retrieval is sparse, simplify restrictive wording or use established
  terminology. A restriction left out of the search wording still has to be met by
  the evidence. Do not broaden the RQ, and do not treat broader evidence as a direct
  answer.
- target_diagnostics, if supplied, counts unique publications per target across
  iterations. relevant_count means an overall-RQ screening score of 3 or more. It
  does not prove the paper answers that individual subquestion. screened_count
  leaves out publications not yet screened. relevance_rate is relevant divided by
  retrieved (0 to 1), and null if nothing was retrieved or screening is incomplete.
  Null does not mean zero.
- Treat the diagnostics as hints: few retrieved, relax a restrictive term; many
  retrieved with low relevance, make the terms more specific; relevant work but not
  enough coverage, try another in-scope evidence angle. A target is covered with two
  relevant publications. If diagnostics are missing, do not make up counts or causes.
- target_gaps, if supplied, lists for each target what its relevant publications
  lacked relative to that subquestion, as judged from abstracts. Turn a gap into a
  change in the query terms inside the target's existing scope, not into a new
  subquestion or topic.
- Gaps about the sample or population suggest population terms; gaps about what was
  measured or reported suggest measurement or outcome terms; gaps saying the
  exposure or practice was not specified suggest naming it more precisely.
- A gap saying an abstract does not report something is weak evidence. Use it to add
  a term, not to drop the terms that found the relevant paper.
- If no gaps are given for a target, do not invent any; use the diagnostics only.
- Use a gap to choose search terms; do not paste its wording into a query.
- In reasoning, give for each target the previous strategy, the new strategy, why
  the change should help, and which gap it responds to ("no gaps" if none were
  given). New words alone are not a useful change."""

# The code enforces exactly one query mapping per subquestion or target
# (_validate_query_mapping), so the OUTPUT section states "exactly one".
_OUTPUT = """OUTPUT (both modes)
- Return the ResearchPlan schema with the RQ unchanged.
- Every query must have a non-empty subquestion_ids list. Each id must match an
  existing subquestion exactly, and only for subquestions the query is meant to
  address.
- Every targeted subquestion must be covered by exactly one query.
- Do not create duplicate query entries when one query serves several subquestions."""

# Saved runs did not record which prompt produced them, so outputs could not be tied to the
# prompt under test. Labels: "group" = the group's original prompt (never ran with a label);
# "individual-v1" = the first individual rewrite, superseded by individual-v2 (see the step 2
# evidence); "individual-v2" = the refined rewrite; "individual-v3" = current: v2 plus the gap
# section in the requery prompt. Edited by hand: change it whenever the prompt text changes.
# main.py writes it into every saved research state.
PLANNER_PROMPT_VERSION = "individual-v3"

_SHARED_SECTIONS = (_INTRO, _SCOPE, _NEUTRAL_WORDING, _VAGUE_CONSTRUCTS, _QUERIES, _REASONING)
INITIAL_PROMPT = "\n\n".join((*_SHARED_SECTIONS, _INITIAL_MODE, _OUTPUT))
REQUERY_PROMPT = "\n\n".join((*_SHARED_SECTIONS, _REQUERY_MODE, _OUTPUT))


def _query_key(value: str) -> str:
    return " ".join(value.casefold().split())


class RequeryTargetQuery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    subquestion_id: str
    query: str


def _requery_response_format(request: PlannerRequest) -> type[ResearchPlan]:
    """Require one query slot per target at the API response boundary."""
    slots = {}
    for index, target in enumerate(request.targets, 1):
        target_format = create_model(
            f'RequeryTarget{index}', __base__=RequeryTargetQuery,
            subquestion_id=(Literal[target], ...),
        )
        slots[f'target_{index}'] = (target_format, ...)
    queries_format = create_model('RequeryQueries', __config__=ConfigDict(extra='forbid'), **slots)
    return create_model(
        'ResearchPlan', __base__=ResearchPlan,
        search_queries=(queries_format, ...),
    )


def _decode_requery_response(plan: ResearchPlan) -> ResearchPlan:
    if not isinstance(plan.search_queries, BaseModel):
        return plan
    # Identical text chosen for different targets represents one shared search.
    # Each target still appears exactly once; no excess queries are discarded.
    by_query = {}
    for name in type(plan.search_queries).model_fields:
        item = getattr(plan.search_queries, name)
        key = _query_key(item.query)
        if key not in by_query:
            by_query[key] = SearchQuery(query=item.query.strip(), subquestion_ids=[])
        by_query[key].subquestion_ids.append(item.subquestion_id)
    return ResearchPlan(
        research_question=plan.research_question, subquestions=plan.subquestions,
        search_queries=list(by_query.values()), reasoning=plan.reasoning,
    )


def _canonicalise_query_ids(plan: ResearchPlan) -> ResearchPlan:
    """Resolve unambiguous case/whitespace variants to declared IDs."""
    declared = {sq.id for sq in plan.subquestions}
    matches: dict[str, list[str]] = {}
    for sqid in declared:
        matches.setdefault(sqid.strip().casefold(), []).append(sqid)
    queries = []
    for query in plan.search_queries:
        ids = []
        for sqid in query.subquestion_ids:
            candidates = matches.get(sqid.strip().casefold(), [])
            ids.append(candidates[0] if sqid not in declared and len(candidates) == 1 else sqid)
        queries.append(query.model_copy(update={"subquestion_ids": ids}))
    return plan.model_copy(update={"search_queries": queries})


def _validate_query_mapping(
    subquestions: list[Subquestion],
    queries: list[SearchQuery],
    targets: list[str] | None = None,
    previous_queries: list[SearchQuery] | None = None,
) -> None:
    ids = [sq.id for sq in subquestions]
    if len(ids) != len(set(ids)) or any(not sq.id.strip() or not sq.question.strip() for sq in subquestions):
        raise ValueError("Subquestions must have unique, nonempty IDs and questions.")
    allowed = set(ids)
    required = set(ids) if targets is None else set(targets)
    if not required.issubset(allowed):
        raise ValueError("Target contains an unknown subquestion ID.")
    if targets is not None and len(targets) != len(required):
        raise ValueError("Duplicate target subquestion IDs.")
    counts = {sqid: 0 for sqid in required}
    seen = set()
    previous = {_query_key(q.query) for q in (previous_queries or [])}
    for entry in queries:
        key = _query_key(entry.query)
        if not key or key in seen or key in previous:
            raise ValueError("Empty, duplicate, or previously executed search query.")
        seen.add(key)
        if not entry.subquestion_ids or len(entry.subquestion_ids) != len(set(entry.subquestion_ids)):
            raise ValueError("Each query needs unique, nonempty subquestion IDs.")
        for sqid in entry.subquestion_ids:
            if sqid not in required:
                raise ValueError(f"Query targets non-requested or unknown subquestion: {sqid}")
            counts[sqid] += 1
    if any(count != 1 for count in counts.values()):
        raise ValueError(f"Exactly one query mapping required per target: {counts}")


def plan_research(request: PlannerRequest, tracker: APIUsageTracker | None = None) -> ResearchPlan:
    """Use one LLM interface and one output schema; the system prompt is chosen by mode."""
    if not request.original_rq.strip():
        raise ValueError("Research question cannot be empty.")
    if request.mode == "initial":
        if request.targets or request.existing_subquestions or request.queries_already_run:
            raise ValueError("Initial planning requires empty targets, subquestions and history.")
    else:
        if not request.existing_subquestions or not request.targets:
            raise ValueError("Requery requires existing subquestions and target IDs.")
        _validate_query_mapping(request.existing_subquestions, [], targets=[])  # validate IDs
        valid_ids = {sq.id for sq in request.existing_subquestions}
        if len(request.targets) != len(set(request.targets)) or not set(request.targets) <= valid_ids:
            raise ValueError("Requery targets must be unique existing subquestion IDs.")
    if tracker is not None:
        tracker.check_budget()
    response = client.responses.parse(
        model=model_name(),
        input=[
            {"role": "system", "content": INITIAL_PROMPT if request.mode == "initial" else REQUERY_PROMPT},
            {"role": "user", "content": json.dumps(request.model_dump(), ensure_ascii=False)},
        ],
        text_format=ResearchPlan if request.mode == 'initial' else _requery_response_format(request),
        temperature=0,
        **reasoning_options(),
    )
    if tracker is not None:
        tracker.record_openai_response(response, f"planner_{request.mode}")
    plan = response.output_parsed
    if plan is None:
        raise ValueError("Planner returned no structured research plan.")
    if request.mode == 'requery':
        plan = _decode_requery_response(plan)
    if plan.research_question != request.original_rq:
        raise ValueError("Planner changed the original research question.")
    plan = _canonicalise_query_ids(plan)
    if request.mode == "initial":
        if not MIN_SUBQUESTIONS <= len(plan.subquestions) <= MAX_SUBQUESTIONS:
            raise ValueError("Initial plan must contain 2–4 subquestions.")
        _validate_query_mapping(plan.subquestions, plan.search_queries)
    else:
        if plan.subquestions != request.existing_subquestions:
            raise ValueError("Requery must preserve all existing subquestions exactly.")
        _validate_query_mapping(
            plan.subquestions, plan.search_queries,
            targets=request.targets, previous_queries=request.queries_already_run,
        )
    return plan


def create_research_plan(
    research_question: str, tracker: APIUsageTracker | None = None
) -> ResearchPlan:
    """Backwards-compatible entry point for the current Controller's initial call."""
    return plan_research(
        PlannerRequest(original_rq=research_question, mode="initial"), tracker=tracker
    )
