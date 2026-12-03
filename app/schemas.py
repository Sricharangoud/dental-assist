from datetime import date
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ExplainRequest(BaseModel):
    """Input payload for POST /explain."""

    denial_code: str = Field(..., min_length=1, max_length=64, description="CARC/RARC or payer denial code")
    reason_text: str = Field(..., min_length=1, max_length=2000, description="Denial reason description")


class ExplainResponse(BaseModel):
    """Strict JSON output schema for denial explanation."""

    category: str = Field(..., min_length=1, description="Denial category or 'needs human review'")
    root_cause: str = Field(..., min_length=1, description="Root cause grounded in retrieved KB")
    recommended_action: str = Field(..., min_length=1, description="Actionable next steps from KB")
    sources: List[str] = Field(default_factory=list, description="Retrieved KB source filenames")
    confidence: Optional[float] = Field(default=None, description="Top retrieval similarity score")
    needs_human_review: bool = Field(default=False, description="True if retrieval confidence is low")

    @field_validator("category", "root_cause", "recommended_action")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank")
        return value.strip()


class DenialRateRow(BaseModel):
    """Aggregated denial rate row by payer, department, and week."""

    payer: str
    department: str
    week_start: date
    total_claims: int
    denied_claims: int
    denial_rate: float


class PayerAnomalyRow(BaseModel):
    """Payer weekly denial rate anomaly exceeding mean + 2 * std."""

    payer: str
    week_start: date
    total_claims: int
    denied_claims: int
    weekly_denial_rate: float
    mean_denial_rate: float
    std_denial_rate: float
    threshold: float
    z_score: float


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    database: str
    kb_chunks: int
    llm_provider: str
