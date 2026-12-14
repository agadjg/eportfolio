
# Shared state models for the research process, including search records, publications, execution state, and overall research state.
from typing import Any, Literal
from pydantic import BaseModel, Field


class SearchRecord(BaseModel):
    query: str
    subquestion_id: str  # Legacy primary ID; retained for current Controller compatibility.
    subquestion_ids: list[str] = Field(default_factory=list)
    iteration: int
    results_count: int = 0


class Publication(BaseModel):
    publication_id: str
    title: str
    abstract: str = ""
    authors: list[str] = Field(default_factory=list)
    publication_year: int | None = None
    doi: str | None = None
    work_type: str | None = None
    cited_by_count: int | None = None
    relevance_score: int | None = None
    relevance_justification: str | None = None
    key_findings: list[str] = Field(default_factory=list)
    gaps_by_subquestion: dict[str, list[str]] = Field(default_factory=dict)
    retrieved_for_subquestion_ids: list[str] = Field(default_factory=list)


class RevisionRecord(BaseModel):
    """One requery call. Pilot: requery swapped terminology without explaining the link to the
    question, so each call records the gaps given, old and new queries, and the planner's reason."""
    iteration: int
    target_subquestion_ids: list[str] = Field(default_factory=list)
    gaps: dict[str, list[str]] = Field(default_factory=dict)
    old_queries: dict[str, list[str]] = Field(default_factory=dict)
    new_queries: list[dict[str, Any]] = Field(default_factory=list)
    # What the planner returned before the controller dropped non-target ids and already-run
    # queries; new_queries holds only what was queued, so both are kept to show the difference.
    planner_queries: list[dict[str, Any]] = Field(default_factory=list)
    reason: str = ""


class CallRecord(BaseModel):
    """One API call. Pilot: the adaptive agent cost more than the baseline; per-call stage, model
    and tokens show where. None means not reported, never 0 for unknown."""
    stage: str
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


class DoiResult(BaseModel):
    doi: str
    # not_found means no Crossref record (DataCite DOIs also return 404), not a wrong DOI.
    status: Literal["found", "not_found", "error"]


class DoiCheck(BaseModel):
    """Counts cited DOIs that have a Crossref record. It is a reference check only, not a
    judgement of source quality, relevance or evidence sufficiency."""
    total_checked: int = 0
    found: int = 0
    not_found: int = 0
    errors: int = 0
    # Cited publications with no DOI or one that cannot be looked up; never sent to Crossref.
    without_doi: int = 0
    results: list[DoiResult] = Field(default_factory=list)


class ExecutionState(BaseModel):
    iteration: int = 0
    api_calls: int = 0
    tokens_used: int = 0
    runtime_seconds: float = 0.0
    unresolved_subquestion_ids: list[str] = Field(default_factory=list)

    # Pilot: adaptive gained coverage at a higher cost than the baseline. Input and output
    # tokens are kept apart so cost uses the same method as baseline.estimate_cost.
    input_tokens: int = 0
    output_tokens: int = 0
    # OpenAlex calls counted separately so retrieval cost compares like for like with the baseline.
    retrieval_calls: int = 0
    # False if any call did not report usage, so cost shows as unknown rather than understated.
    usage_complete: bool = True
    # One entry per API call, to show which stages drive the higher adaptive cost seen in the pilot.
    call_log: list[CallRecord] = Field(default_factory=list)
    # Same method as the baseline's estimate_cost, so the pilot's cost gap compares directly.
    estimated_cost: dict[str, Any] | None = None

    status: Literal[
        "not_started",
        "running",
        "evidence_sufficient",
        "coverage_met",
        # Kept so older saved states still load; new runs emit one of the two values below.
        "operational_limit_reached",
        # Pilot: both runs ended with insufficient evidence, and operational_limit_reached did not
        # say whether the iteration limit or the API/token budget stopped the run.
        "iteration_limit_reached",
        "budget_exhausted",
        "no_new_queries",
        "failed",
    ] = "not_started"


class ResearchState(BaseModel):
    research_question: str = ""

    # Planner output
    plan: dict[str, Any] = Field(default_factory=dict)
    plan_history: list[dict[str, Any]] = Field(
        default_factory=list
    )

    # Retrieval: each pending query may target multiple subquestion IDs.
    pending_search_queries: list[dict[str, Any]] = Field(
        default_factory=list
    )
    search_history: list[SearchRecord] = Field(
        default_factory=list
    )
    publications: list[Publication] = Field(
        default_factory=list
    )

    # Evaluation
    publication_mappings: dict[str, list[str]] = Field(
        default_factory=dict
    )
    assessment_results: dict[str, Any] = Field(
        default_factory=dict
    )
    retrieval_diagnostics: dict[str, dict[str, Any]] = Field(default_factory=dict)

    # Reporting and verification
    draft_report: str | None = None
    verification_results: dict[str, Any] | None = None
    final_report: str | None = None
    human_review_path: str | None = None

    # Execution tracking
    execution: ExecutionState = Field(
        default_factory=ExecutionState
    )

    mapping_assessed_ids: list[str] = Field(default_factory=list)

    # Pilot: subquestions drifted from the research aim and the planner added assumptions and
    # favoured positive outcomes; the label ties each run to the prompt wording that produced it.
    planner_prompt_version: str | None = None
    # Pilot: requery swapped terminology without explaining the connection; one record per call.
    revision_log: list[RevisionRecord] = Field(default_factory=list)
    # Cited DOIs with a Crossref record (reference check only); None means the check was not run.
    doi_check: DoiCheck | None = None
