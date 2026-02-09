"""
Session-scoped memory for user preferences and conversation state.
Agents read/write via a shared interface; memory persists for the session.
"""
from typing import Any, Optional

from app.schemas.models import UserPreferences, ResearchResult, WeatherResult, RecommendationResult


class SessionMemory:
    """
    In-memory store for a single user session.
    Holds preferences, research, weather, and final recommendations.
    """

    def __init__(self, session_id: str = "default") -> None:
        self.session_id = session_id
        self.preferences = UserPreferences()
        self.research_result: Optional[ResearchResult] = None
        self.weather_result: Optional[WeatherResult] = None
        self.recommendation_result: Optional[RecommendationResult] = None
        self.chat_history: list[dict[str, str]] = []

    def get_preferences(self) -> UserPreferences:
        """Return current user preferences."""
        return self.preferences

    def update_preferences(self, **kwargs: Any) -> None:
        """Update preferences with given fields (only non-None)."""
        for k, v in kwargs.items():
            if hasattr(self.preferences, k) and v is not None:
                setattr(self.preferences, k, v)

    def set_preferences(self, prefs: UserPreferences) -> None:
        """Replace preferences entirely."""
        self.preferences = prefs

    def get_research(self) -> Optional[ResearchResult]:
        """Return stored research result."""
        return self.research_result

    def set_research(self, result: ResearchResult) -> None:
        """Store research result."""
        self.research_result = result

    def get_weather(self) -> Optional[WeatherResult]:
        """Return stored weather result."""
        return self.weather_result

    def set_weather(self, result: WeatherResult) -> None:
        """Store weather result."""
        self.weather_result = result

    def get_recommendation(self) -> Optional[RecommendationResult]:
        """Return stored recommendation result."""
        return self.recommendation_result

    def set_recommendation(self, result: RecommendationResult) -> None:
        """Store recommendation result."""
        self.recommendation_result = result

    def add_message(self, role: str, content: str) -> None:
        """Append a chat message (role: 'user' or 'assistant')."""
        self.chat_history.append({"role": role, "content": content})

    def get_chat_history(self) -> list[dict[str, str]]:
        """Return full chat history."""
        return self.chat_history.copy()


# Global session store keyed by session_id (for multi-session support)
_sessions: dict[str, SessionMemory] = {}


def get_session(session_id: str = "default") -> SessionMemory:
    """Get or create a session memory for the given session_id."""
    if session_id not in _sessions:
        _sessions[session_id] = SessionMemory(session_id=session_id)
    return _sessions[session_id]
