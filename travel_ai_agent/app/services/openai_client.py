"""
OpenAI API client for LLM calls used by agents.
"""
import os
from typing import Optional

from langchain_openai import ChatOpenAI
from langchain_core.language_models.chat_models import BaseChatModel

from dotenv import load_dotenv

# Load .env first; then .env.example so keys in either file work
load_dotenv()
load_dotenv(".env.example")


def get_llm(
    model: str = "gpt-4o-mini",
    temperature: float = 0.3,
    api_key: Optional[str] = None,
) -> BaseChatModel:
    """
    Return a LangChain ChatOpenAI instance.

    Args:
        model: Model name (e.g. gpt-4o-mini, gpt-4o).
        temperature: Sampling temperature.
        api_key: Optional override for OPENAI_API_KEY.

    Returns:
        Configured ChatOpenAI instance.
    """
    key = api_key or os.getenv("OPENAI_API_KEY")
    if not key:
        raise ValueError("OPENAI_API_KEY must be set in environment or passed as api_key")
    return ChatOpenAI(
        model=model,
        temperature=temperature,
        api_key=key,
    )
