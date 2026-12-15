"""Pydantic v2 request/response schemas (DOC-14 §6)."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ReportCategory = Literal[
    "upi_payment_fraud", "phishing", "impersonation", "fake_support",
    "investment_fraud", "identity_abuse", "account_takeover", "malware",
    "data_exposure", "social_engineering", "vulnerability_disclosure", "other",
]

SubmissionStatus = Literal[
    "submitted", "ai_analyzed", "under_review", "more_information_required",
    "verified", "rejected", "duplicate", "restricted", "resolved", "archived",
]


class ProposedSolutionInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=5, max_length=200)
    summary: str = Field(min_length=20, max_length=4000)
    solution_type: Literal[
        "recovery_guidance", "prevention_guide", "corrective_action",
        "mitigation_steps", "community_workaround",
    ] = "community_workaround"
    recovery_steps: list[str] = Field(default_factory=list, max_length=20)
    prevention_steps: list[str] = Field(default_factory=list, max_length=20)
    contains_sensitive_claims: bool = False


class ReportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    category: ReportCategory
    title: str = Field(min_length=5, max_length=180)
    description: str = Field(min_length=20, max_length=20000)
    channel: Literal[
        "messaging_application", "phone", "phone_call", "email", "website",
        "social_media", "in_person", "other",
    ] | None = None
    region_code: str | None = Field(default=None, min_length=2, max_length=8)
    is_ongoing: Literal["yes", "no", "unsure"] | None = None
    occurred_at: datetime | None = None
    consent_flags: dict = Field(default_factory=dict)
    proposed_solution: ProposedSolutionInput | None = None


class ReportUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=5, max_length=180)
    description: str | None = Field(default=None, min_length=20, max_length=20000)
    channel: Literal[
        "messaging_application", "phone", "phone_call", "email", "website",
        "social_media", "in_person", "other",
    ] | None = None
    region_code: str | None = Field(default=None, min_length=2, max_length=8)
    is_ongoing: Literal["yes", "no", "unsure"] | None = None
    occurred_at: datetime | None = None


class EvidenceIntentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    original_filename: str | None = Field(default=None, max_length=255)
    media_type: str = Field(min_length=3, max_length=120)
    byte_size: int = Field(gt=0, le=50 * 1024 * 1024)  # 50 MiB (config.jsonc limit)
    sha256_hex: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")


class EvidenceComplete(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ReviewDecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal[
        "request_more_information", "reject", "mark_duplicate", "restrict", "escalate",
    ]
    reason_code: str = Field(min_length=3, max_length=80)
    review_notes: str | None = Field(default=None, max_length=4000)


class VerifyPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reason_code: str = Field(min_length=3, max_length=80)
    review_notes: str | None = Field(default=None, max_length=4000)


class PublicationDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approve: bool
    reason_code: str = Field(min_length=3, max_length=80)
    review_notes: str | None = Field(default=None, max_length=4000)


class CommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=1, max_length=4000)
    parent_comment_id: str | None = None


class QuizSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answers: list[dict] = Field(min_length=1, max_length=30)


SolutionType = Literal[
    "recovery_guidance", "prevention_guide", "corrective_action",
    "mitigation_steps", "community_workaround",
]


class CaseAssignRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_id: str
    sanitized_case_brief: str | None = Field(default=None, max_length=4000)
    start_investigation: bool = False


class OrganizationResponseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    organization_id: str
    response_type: Literal[
        "acknowledgment", "investigation_update", "corrective_action",
        "recovery_guidance", "prevention_advisory",
    ]
    title: str = Field(min_length=5, max_length=200)
    body: str = Field(min_length=20, max_length=10000)
    corrective_actions: list[str] = Field(default_factory=list, max_length=20)
    contains_sensitive_claims: bool = False


class OrganizationResponseReview(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["verify", "request_changes", "reject"]
    publish_publicly: bool = False
    review_notes: str | None = Field(default=None, max_length=4000)


class SolutionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    report_id: str | None = None
    threat_id: str | None = None
    organization_id: str | None = None
    category: ReportCategory
    solution_type: SolutionType
    submitter_role_label: Literal[
        "reporter", "community_member", "researcher", "organization_member"
    ] = "community_member"
    title: str = Field(min_length=5, max_length=200)
    summary: str = Field(min_length=20, max_length=4000)
    recovery_steps: list[str] = Field(default_factory=list, max_length=20)
    prevention_steps: list[str] = Field(default_factory=list, max_length=20)
    corrective_actions: list[str] = Field(default_factory=list, max_length=20)
    contains_sensitive_claims: bool = False


class SolutionCorrectionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    revision_type: Literal["update", "correction"] = "correction"
    title: str = Field(min_length=5, max_length=200)
    summary: str = Field(min_length=20, max_length=4000)
    recovery_steps: list[str] = Field(default_factory=list, max_length=20)
    prevention_steps: list[str] = Field(default_factory=list, max_length=20)
    corrective_actions: list[str] = Field(default_factory=list, max_length=20)
    change_reason: str = Field(min_length=3, max_length=1000)
    contains_sensitive_claims: bool = False


class SolutionReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["verify", "request_changes", "reject"]
    verification_notes: str | None = Field(default=None, max_length=4000)
    sanitized_public_title: str | None = Field(default=None, min_length=5, max_length=200)
    sanitized_public_summary: str | None = Field(default=None, min_length=20, max_length=4000)


class SolutionPublishDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    approve: bool = True
    notes: str | None = Field(default=None, max_length=4000)


class RevisionReviewDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "reject"]
    review_notes: str | None = Field(default=None, max_length=4000)


class SolutionRatingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=1, le=5)
    is_helpful: bool = True
    feedback_note: str | None = Field(default=None, max_length=500)


class SolutionCommentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=2, max_length=4000)
    parent_comment_id: str | None = None
    organization_id: str | None = None


class CommentModerationDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal["approve", "reject"]


class CaseResolvePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    resolution_summary: str = Field(min_length=10, max_length=4000)


class ModerationDecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: Literal[
        "under_review", "more_information_required", "verified",
        "rejected", "restricted", "resolved", "archived",
    ]
    reason: str = Field(min_length=10, max_length=2000)
