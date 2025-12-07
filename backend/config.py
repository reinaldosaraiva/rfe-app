"""Configuration for RFE."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""

    # Qdrant Cloud
    QDRANT_URL: str = "https://5f8cd49b-088b-44a3-a936-8df4bcce5cdd.us-east4-0.gcp.cloud.qdrant.io:6333"
    QDRANT_API_KEY: str = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJhY2Nlc3MiOiJtIn0.O1YeyUERw-P4B--Gss_kWQjXxjexWcNCYJQInPwgpKE"
    QDRANT_COLLECTION: str = "portarias_cge_pi"

    # LLM Providers
    ANTHROPIC_API_KEY: str = ""  # Set via ANTHROPIC_API_KEY env var

    # Opus Extended Thinking Configuration (Optimized for RFE)
    # Based on: https://docs.anthropic.com/en/docs/build-with-claude/extended-thinking
    OPUS_MODEL: str = "claude-opus-4-5-20251101"
    OPUS_MAX_TOKENS: int = 32000  # Sweet spot: quality + no timeout
    OPUS_THINKING_ENABLED: bool = True
    OPUS_THINKING_BUDGET: int = 16000  # Best for complex legal analysis
    OPUS_STREAM: bool = True  # Required for max_tokens > 21,333

    # Embeddings
    EMBEDDING_MODEL: str = "BAAI/bge-m3"
    EMBEDDING_DIMENSION: int = 1024

    # Chunking
    MAX_CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 100

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()


# Helper functions for Anthropic API calls with Extended Thinking
def get_opus_thinking_config() -> dict:
    """Get Extended Thinking configuration for Opus API calls.

    Returns dict ready to use with Anthropic Messages API.

    Usage:
        config = get_opus_thinking_config()
        response = client.messages.create(
            model=config["model"],
            max_tokens=config["max_tokens"],
            thinking=config["thinking"],
            stream=config["stream"],
            messages=[...]
        )
    """
    config = {
        "model": settings.OPUS_MODEL,
        "max_tokens": settings.OPUS_MAX_TOKENS,
        "stream": settings.OPUS_STREAM,
    }

    if settings.OPUS_THINKING_ENABLED:
        config["thinking"] = {
            "type": "enabled",
            "budget_tokens": settings.OPUS_THINKING_BUDGET,
        }

    return config


def get_opus_api_payload(messages: list[dict]) -> dict:
    """Get complete API payload for Anthropic with Extended Thinking.

    Args:
        messages: List of message dicts [{"role": "user", "content": "..."}]

    Returns:
        Complete payload dict for httpx POST to Anthropic API.
    """
    payload = {
        "model": settings.OPUS_MODEL,
        "max_tokens": settings.OPUS_MAX_TOKENS,
        "messages": messages,
    }

    if settings.OPUS_THINKING_ENABLED:
        payload["thinking"] = {
            "type": "enabled",
            "budget_tokens": settings.OPUS_THINKING_BUDGET,
        }

    # Note: temperature and top_p are NOT compatible with thinking
    # Do NOT add them when thinking is enabled

    return payload
