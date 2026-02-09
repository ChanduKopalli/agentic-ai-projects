"""
Orchestrator: coordinates the multi-agent flow.
1) User Preference Agent collects missing info (follow-up questions).
2) When ready, Research Agent runs Tavily search.
3) Weather Agent runs Tavily search for weather.
4) Recommendation Agent produces final 3-5 recommendations.
"""
from typing import Any

from app.memory.session_memory import SessionMemory, get_session
from app.agents.preference_agent import run_preference_agent
from app.agents.research_agent import run_research_agent
from app.agents.weather_agent import run_weather_agent
from app.agents.recommendation_agent import run_recommendation_agent


def process_message(
    user_message: str,
    session_id: str = "default",
) -> dict[str, Any]:
    """
    Process one user message through the agent pipeline.

    - If preferences are incomplete: Preference Agent responds with follow-up questions.
    - If preferences are complete: run Research -> Weather -> Recommendation and return
      the final recommendation response plus structured data for the UI.

    Args:
        user_message: The user's input text.
        session_id: Session identifier for memory.

    Returns:
        Dict with:
          - "response": str (message to show the user)
          - "ready": bool (True if we have final recommendations)
          - "recommendations": list of recommendation dicts (if ready)
          - "summary": str (if ready)
    """
    memory = get_session(session_id)
    response_text, ready = run_preference_agent(user_message, memory)

    if not ready:
        return {
            "response": response_text,
            "ready": False,
            "recommendations": [],
            "summary": None,
        }

    # Run research -> weather -> recommendation
    prefs = memory.get_preferences()
    research = run_research_agent(prefs)
    memory.set_research(research)
    weather = run_weather_agent(research, prefs)
    memory.set_weather(weather)
    rec_result = run_recommendation_agent(prefs, research, weather)
    memory.set_recommendation(rec_result)

    # Build user-facing response
    lines = [response_text, ""]
    if rec_result.summary:
        lines.append(rec_result.summary)
    lines.append("")
    for i, r in enumerate(rec_result.recommendations, 1):
        lines.append(f"**{i}. {r.name}**")
        lines.append(r.reasoning)
        if r.estimated_budget_min is not None or r.estimated_budget_max is not None:
            lines.append(f"  Estimated budget: ${r.estimated_budget_min or 0:,.0f} - ${r.estimated_budget_max or 0:,.0f}")
        if r.best_travel_window:
            lines.append(f"  Best time: {r.best_travel_window}")
        if r.highlights:
            lines.append("  Highlights: " + ", ".join(r.highlights[:4]))
        lines.append("")

    return {
        "response": "\n".join(lines).strip(),
        "ready": True,
        "recommendations": [r.model_dump() for r in rec_result.recommendations],
        "summary": rec_result.summary,
    }
