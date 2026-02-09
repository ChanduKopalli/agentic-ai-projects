"""
Pydantic models for travel preferences, research, weather, and recommendations.
"""
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class TravelStyle(str, Enum):
    """User's preferred travel style."""

    LUXURY = "luxury"
    BUDGET = "budget"
    ADVENTURE = "adventure"
    RELAXED = "relaxed"


class Scope(str, Enum):
    """Domestic or international travel."""

    DOMESTIC = "domestic"
    INTERNATIONAL = "international"


class UserPreferences(BaseModel):
    """Collected user travel preferences (session memory)."""

    budget_min: Optional[float] = Field(None, description="Minimum budget in USD")
    budget_max: Optional[float] = Field(None, description="Maximum budget in USD")
    num_people: Optional[int] = Field(None, ge=1, description="Number of travelers")
    travel_dates: Optional[str] = Field(None, description="Preferred travel dates or window")
    preferred_climate: Optional[str] = Field(None, description="Preferred climate (e.g. warm, cool)")
    domestic_or_international: Optional[Scope] = Field(None, description="Domestic or international")
    travel_style: Optional[TravelStyle] = Field(None, description="Travel style")
    raw_request: Optional[str] = Field(None, description="Original user request text")

    def to_flat_dict(self) -> dict:
        """Return a flat dict suitable for agent prompts; omit None."""
        return {k: v for k, v in self.model_dump().items() if v is not None}


class DestinationInfo(BaseModel):
    """Single destination from research."""

    name: str
    region: Optional[str] = None
    highlights: list[str] = Field(default_factory=list)
    seasonal_notes: Optional[str] = None
    advisories: Optional[str] = None
    source_summary: Optional[str] = None


class ResearchResult(BaseModel):
    """Structured output from the Research Agent."""

    destinations: list[DestinationInfo] = Field(default_factory=list)
    seasonal_insights: Optional[str] = None
    travel_advisories: Optional[str] = None
    raw_summary: Optional[str] = None


class WeatherInfo(BaseModel):
    """Weather data for a destination."""

    destination: str
    current_conditions: Optional[str] = None
    seasonal_trends: Optional[str] = None
    suitable: bool = True
    reason: Optional[str] = None


class WeatherResult(BaseModel):
    """Structured output from the Weather Agent."""

    weather_by_destination: list[WeatherInfo] = Field(default_factory=list)
    summary: Optional[str] = None


class DestinationRecommendation(BaseModel):
    """A single recommended destination with reasoning and budget."""

    name: str
    reasoning: str
    estimated_budget_min: Optional[float] = None
    estimated_budget_max: Optional[float] = None
    best_travel_window: Optional[str] = None
    highlights: list[str] = Field(default_factory=list)


class RecommendationResult(BaseModel):
    """Final output from the Recommendation Agent."""

    recommendations: list[DestinationRecommendation] = Field(default_factory=list)
    summary: Optional[str] = None
