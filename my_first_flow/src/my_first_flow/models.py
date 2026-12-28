"""Structured outputs produced by the crews."""

from pydantic import BaseModel, Field


class CustomerProfile(BaseModel):
    preferred_families: list[str] = Field(
        default_factory=list, description="Fragrance families the customer likes"
    )
    preferred_notes: list[str] = Field(
        default_factory=list, description="Scent notes the customer likes"
    )
    avoided_notes: list[str] = Field(
        default_factory=list, description="Scent notes the customer wants to avoid"
    )
    summary: str = Field(
        default="", description="One-sentence summary of the customer's taste"
    )


class PerfumeRating(BaseModel):
    sku: str = Field(
        default="", description="SKU copied exactly from the candidate list"
    )
    scent_match: int = Field(
        default=0, description="Match with the customer's taste, 0 to 10"
    )
    occasion_match: int = Field(
        default=0, description="Suitability for the occasion, 0 to 10"
    )
    reason: str = Field(
        default="", description="Why this perfume fits, citing its catalog notes"
    )


class PerfumeRatings(BaseModel):
    ratings: list[PerfumeRating] = Field(
        default_factory=list, description="One rating for each candidate perfume"
    )


class Perfume(BaseModel):
    sku: str
    name: str
    brand: str
    family: str
    notes: str
    price: float
    stock: int


class Recommendation(BaseModel):
    sku: str
    name: str
    brand: str
    price: float
    remaining_budget: float
    score: float
    reason: str
