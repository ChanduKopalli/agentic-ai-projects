"""
Tavily Search API client for live web search used by Research and Weather agents.
"""
import os
from typing import Optional

from dotenv import load_dotenv

# Load .env first; then .env.example so keys in either file work
load_dotenv()
load_dotenv(".env.example")


def get_tavily_client():
    """
    Return a Tavily client instance. Uses tavily-python package.

    Returns:
        Tavily client (tavily.TavilyClient) for search.

    Raises:
        ValueError: If TAVILY_API_KEY is not set.
    """
    try:
        from tavily import TavilyClient
    except ImportError:
        raise ImportError("tavily-python is required. Install with: pip install tavily-python")

    key = os.getenv("TAVILY_API_KEY")
    if not key:
        raise ValueError("TAVILY_API_KEY must be set in environment")
    return TavilyClient(api_key=key)


def tavily_search(
    query: str,
    max_results: int = 5,
    search_depth: str = "basic",
    include_domains: Optional[list[str]] = None,
) -> list[dict]:
    """
    Run a Tavily search and return results as list of dicts.

    Args:
        query: Search query string.
        max_results: Max number of results to return.
        search_depth: 'basic' or 'advanced'.
        include_domains: Optional list of domains to restrict search.

    Returns:
        List of result dicts with 'url', 'content', 'title', etc.
    """
    client = get_tavily_client()
    kwargs = {
        "query": query,
        "max_results": max_results,
        "search_depth": search_depth,
    }
    if include_domains:
        kwargs["include_domains"] = include_domains
    response = client.search(**kwargs)
    return response.get("results", [])
