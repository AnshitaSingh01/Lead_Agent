from typing import Literal
from pydantic import BaseModel, Field


class TeamMember(BaseModel):
    name: str
    role: str
    employer: str = Field(description="Company this person works at, exactly as the text indicates")
    linkedin_url: str | None = None


class LLMExtraction(BaseModel):
    """Sirf ye fields LLM bharega."""
    company_overview: str = Field(description="Exactly 2 sentences on what the company does")
    target_audience: str = Field(description="Who the product is built for")
    leadership: list[TeamMember] = Field(
        default_factory=list,
        description="Only people named in the given content. Never guess.",
    )


class TokenUsage(BaseModel):
    input_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0


class CompanyResult(BaseModel):
    """output.json mein har domain ka final record."""
    domain: str
    status: Literal["success", "partial", "failed"]
    company_overview: str | None = None
    target_audience: str | None = None
    contact_emails: list[str] = Field(default_factory=list)
    leadership: list[TeamMember] = Field(default_factory=list)
    data_confidence_score: float = Field(default=0.0, ge=0.0, le=1.0)
    pages_crawled: list[str] = Field(default_factory=list)
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    errors: list[str] = Field(default_factory=list)