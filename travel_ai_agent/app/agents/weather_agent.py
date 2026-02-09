"""
Weather Agent: uses live web search to fetch current weather and seasonal trends
for candidate destinations. Filters out destinations with bad conditions.
"""
import json
from typing import Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from app.schemas.models import (
    DestinationInfo,
    ResearchResult,
    UserPreferences,
    WeatherInfo,
    WeatherResult,
)
from app.services.openai_client import get_llm
from app.services.tavily_client import tavily_search


def run_weather_agent(
    research: ResearchResult,
    preferences: UserPreferences,
) -> WeatherResult:
    """
    Fetch weather info for each destination from research; filter by suitability.

    Args:
        research: ResearchResult with destinations.
        preferences: User preferences (e.g. travel_dates, preferred_climate).

    Returns:
        WeatherResult with weather_by_destination and summary.
    """
    destinations = research.destinations or []
    if not destinations:
        return WeatherResult(weather_by_destination=[], summary="No destinations to check.")

    dates = (preferences.travel_dates or "next month").lower()
    climate_pref = (preferences.preferred_climate or "any").lower()
    all_snippets: list[str] = []
    dest_names = [d.name for d in destinations[:8]]

    for name in dest_names:
        try:
            results = tavily_search(
                f"Current weather and seasonal weather forecast {name} {dates}",
                max_results=3,
            )
            for r in results:
                content = r.get("content") or r.get("title") or ""
                if content:
                    all_snippets.append(f"[{name}]: {content[:600]}")
        except Exception:
            all_snippets.append(f"[{name}]: No weather data found.")

    combined = "\n\n".join(all_snippets)
    if not combined.strip():
        return WeatherResult(
            weather_by_destination=[
                WeatherInfo(destination=d.name, suitable=True, reason="No data; assuming suitable.")
                for d in destinations
            ],
            summary="Weather data unavailable; all destinations left in list.",
        )

    llm = get_llm(temperature=0.2)
    sys = """You are a travel weather assistant. Given search results about weather, output a JSON object with:
- "weather_by_destination": array of objects, each with "destination" (name), "current_conditions" (string), "seasonal_trends" (string), "suitable" (boolean), "reason" (short string). Mark suitable=false if weather is clearly bad for travel (e.g. extreme heat, storms, monsoon) in the given period; otherwise suitable=true.
- "summary": short overall weather summary.

User prefers climate: prefer suitable=true when conditions match or are acceptable. Output only valid JSON."""
    chain = llm | StrOutputParser()
    raw = chain.invoke([
        SystemMessage(content=sys),
        HumanMessage(content=f"User travel dates/preference: {dates}, climate: {climate_pref}\n\nWeather search results:\n\n{combined}"),
    ])
    raw = (raw or "").strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return WeatherResult(
            weather_by_destination=[
                WeatherInfo(destination=d.name, suitable=True, reason="Parse error; included by default.")
                for d in destinations
            ],
            summary="Could not parse weather analysis.",
        )
    weather_list = []
    for w in data.get("weather_by_destination", []):
        if isinstance(w, dict) and w.get("destination"):
            weather_list.append(
                WeatherInfo(
                    destination=str(w["destination"]),
                    current_conditions=w.get("current_conditions"),
                    seasonal_trends=w.get("seasonal_trends"),
                    suitable=bool(w.get("suitable", True)),
                    reason=w.get("reason"),
                )
            )
    # Ensure we have an entry for every research destination
    found_names = {w.destination for w in weather_list}
    for d in destinations:
        if d.name not in found_names:
            weather_list.append(
                WeatherInfo(destination=d.name, suitable=True, reason="Not in weather response; included.")
            )
    return WeatherResult(
        weather_by_destination=weather_list,
        summary=data.get("summary"),
    )
