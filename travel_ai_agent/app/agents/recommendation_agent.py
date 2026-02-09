"""
Recommendation Agent: combines user preferences, research data, and weather data
to produce 3-5 destination recommendations with reasoning, budget range, and best travel window.
"""
import json
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from app.schemas.models import (
    DestinationRecommendation,
    RecommendationResult,
    ResearchResult,
    UserPreferences,
    WeatherResult,
)
from app.services.openai_client import get_llm


def run_recommendation_agent(
    preferences: UserPreferences,
    research: ResearchResult,
    weather: WeatherResult,
) -> RecommendationResult:
    """
    Produce 3-5 final recommendations with reasoning and budget.

    Args:
        preferences: User preferences.
        research: Research result with destinations.
        weather: Weather result (filters out unsuitable destinations).

    Returns:
        RecommendationResult with 3-5 recommendations.
    """
    suitable_destinations = set()
    if weather and weather.weather_by_destination:
        for w in weather.weather_by_destination:
            if w.suitable:
                suitable_destinations.add(w.destination)
    else:
        suitable_destinations = {d.name for d in (research.destinations or [])}

    dests_for_rec = [d for d in (research.destinations or []) if d.name in suitable_destinations]
    if not dests_for_rec:
        dests_for_rec = research.destinations or []

    prefs_str = json.dumps(preferences.to_flat_dict(), default=str)
    research_str = _serialize_research(research)
    weather_str = _serialize_weather(weather)

    llm = get_llm(temperature=0.3)
    sys = """You are a travel recommendation expert. Based on user preferences, research, and weather, output a JSON object with:
- "recommendations": array of 3 to 5 objects, each with "name", "reasoning" (2-3 sentences), "estimated_budget_min", "estimated_budget_max" (numbers in USD), "best_travel_window" (e.g. "March-May"), "highlights" (array of 2-4 strings). Only include destinations that are weather-suitable and match preferences.
- "summary": one short paragraph summarizing the recommendations.

Output only valid JSON, no markdown."""
    chain = llm | StrOutputParser()
    raw = chain.invoke([
        SystemMessage(content=sys),
        HumanMessage(
            content=f"User preferences:\n{prefs_str}\n\nResearch:\n{research_str}\n\nWeather:\n{weather_str}\n\nCandidate destinations: {[d.name for d in dests_for_rec]}"
        ),
    ])
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return RecommendationResult(
            recommendations=[],
            summary=raw[:500] or "Could not generate recommendations.",
        )
    recs = []
    for r in data.get("recommendations", [])[:5]:
        if isinstance(r, dict) and r.get("name"):
            highlights = r.get("highlights") or []
            if isinstance(highlights, str):
                highlights = [highlights]
            recs.append(
                DestinationRecommendation(
                    name=str(r["name"]),
                    reasoning=str(r.get("reasoning", "")),
                    estimated_budget_min=r.get("estimated_budget_min"),
                    estimated_budget_max=r.get("estimated_budget_max"),
                    best_travel_window=r.get("best_travel_window"),
                    highlights=highlights,
                )
            )
    return RecommendationResult(
        recommendations=recs,
        summary=data.get("summary"),
    )


def _serialize_research(r: Optional[ResearchResult]) -> str:
    if not r:
        return "None"
    parts = [f"Seasonal: {r.seasonal_insights or 'N/A'}", f"Advisories: {r.travel_advisories or 'N/A'}"]
    for d in r.destinations or []:
        parts.append(f"- {d.name}: {d.highlights}; {d.seasonal_notes or ''}")
    return "\n".join(parts)


def _serialize_weather(w: Optional[WeatherResult]) -> str:
    if not w or not w.weather_by_destination:
        return "None"
    parts = [f"Summary: {w.summary or 'N/A'}"]
    for x in w.weather_by_destination:
        parts.append(f"- {x.destination}: suitable={x.suitable}, {x.current_conditions or ''}; {x.reason or ''}")
    return "\n".join(parts)
