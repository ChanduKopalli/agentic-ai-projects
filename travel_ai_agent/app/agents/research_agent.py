"""
Research Agent: uses Tavily Search to find popular destinations matching preferences,
seasonal travel insights, and travel advisories. Returns structured data.
"""
import json
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.output_parsers import StrOutputParser

from app.schemas.models import UserPreferences, ResearchResult, DestinationInfo, Scope
from app.services.openai_client import get_llm
from app.services.tavily_client import tavily_search


def run_research_agent(preferences: UserPreferences) -> ResearchResult:
    """
    Run web search for destinations and travel info; structure results.

    Args:
        preferences: Current user preferences.

    Returns:
        ResearchResult with destinations, seasonal insights, advisories.
    """
    prefs = preferences.to_flat_dict()
    budget = ""
    if prefs.get("budget_min") or prefs.get("budget_max"):
        budget = f" budget around {prefs.get('budget_min') or '?'}-{prefs.get('budget_max') or '?'} USD"
    climate = prefs.get("preferred_climate") or "any"
    style = prefs.get("travel_style")
    style_str = str(style.value) if style else "general"
    domestic = prefs.get("domestic_or_international")
    scope = "domestic USA" if (domestic == Scope.DOMESTIC or domestic == "domestic") else "international"
    dates = prefs.get("travel_dates") or "next 6 months"

    queries = [
        f"Best {scope} travel destinations {dates} {climate} climate {style_str}{budget}",
        f"Seasonal travel tips and best time to visit popular destinations {dates}",
        "Travel advisories and safety tips for international travel 2025",
    ]
    all_snippets: list[str] = []
    for q in queries:
        try:
            results = tavily_search(q, max_results=4)
            for r in results:
                content = r.get("content") or r.get("title") or ""
                if content:
                    all_snippets.append(content[:800])
        except Exception:
            continue

    combined = "\n\n".join(all_snippets[:15])
    if not combined.strip():
        return ResearchResult(
            destinations=[],
            raw_summary="No search results available. Please try again or adjust preferences."
        )

    llm = get_llm(temperature=0.2)
    sys = """You are a travel research assistant. Based on the search results below, output a JSON object with:
- "destinations": array of objects, each with "name", "region" (optional), "highlights" (array of strings), "seasonal_notes" (optional), "advisories" (optional), "source_summary" (optional). Include 5-8 destinations.
- "seasonal_insights": string summary of best times to travel.
- "travel_advisories": string summary of any advisories mentioned.
- "raw_summary": short overall summary.

Output only valid JSON, no markdown."""
    chain = llm | StrOutputParser()
    raw = chain.invoke([
        SystemMessage(content=sys),
        HumanMessage(content=f"Search results:\n\n{combined}\n\nUser preferences: {json.dumps(prefs, default=str)}"),
    ])
    raw = (raw or "").strip()
    # Strip markdown code block if present
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0]
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return ResearchResult(
            destinations=[],
            seasonal_insights=None,
            travel_advisories=None,
            raw_summary=raw[:1000],
        )
    destinations = []
    for d in data.get("destinations", [])[:10]:
        if isinstance(d, dict) and d.get("name"):
            highlights = d.get("highlights") or []
            if isinstance(highlights, str):
                highlights = [highlights]
            destinations.append(
                DestinationInfo(
                    name=str(d["name"]),
                    region=d.get("region"),
                    highlights=highlights,
                    seasonal_notes=d.get("seasonal_notes"),
                    advisories=d.get("advisories"),
                    source_summary=d.get("source_summary"),
                )
            )
    return ResearchResult(
        destinations=destinations,
        seasonal_insights=data.get("seasonal_insights"),
        travel_advisories=data.get("travel_advisories"),
        raw_summary=data.get("raw_summary"),
    )
