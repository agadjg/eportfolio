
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
    """One requery call: what the planner was told and what it returned."""
    iteration: int
    target_subquestion_ids: list[str] = Field(default_factory=list)
    gaps: dict[str, list[str]] = Field(default_factory=dict)
    old_queries: dict[str, list[str]] = Field(default_factory=dict)
    new_queries: list[dict[str, Any]] = Field(default_factory=list)
    reason: str = ""


class CallRecord(BaseModel):
    """One API call. None means the value was not reported (never 0 for unknown)."""
    stage: str
    model: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None


class DoiCheck(BaseModel):
    """Crossref lookup counts for cited DOIs."""
    total_checked: int = 0
    found: int = 0
    not_found: int = 0
    errors: int = 0


class ExecutionState(BaseModel):
    iteration: int = 0
    api_calls: int = 0
    tokens_used: int = 0
    runtime_seconds: float = 0.0
    unresolved_subquestion_ids: list[str] = Field(default_factory=list)

    # Usage split and cost, matching the keys read by baseline.estimate_cost.
    input_tokens: int = 0
    output_tokens: int = 0
    retrieval_calls: int = 0
    usage_complete: bool = True
    call_log: list[CallRecord] = Field(default_factory=list)
    estimated_cost: dict[str, Any] | None = None

    status: Literal[
        "not_started",
        "running",
        "evidence_sufficient",
        "coverage_met",
        "operational_limit_reached",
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

    # Individual changes: planner prompt version, requery revisions, DOI check.
    planner_prompt_version: str | None = None
    revision_log: list[RevisionRecord] = Field(default_factory=list)
    doi_check: DoiCheck | None = None
