from groq import (
    Groq,
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    RateLimitError,
    APIStatusError,
)

from app.config import settings


def create_groq_client():
    if not settings.groq_api_key:
        raise RuntimeError("GROQ_API_KEY is not configured.")

    return Groq(
        api_key=settings.groq_api_key,
        timeout=45.0,
        max_retries=2,
    )


def classify_groq_error(exc):
    if isinstance(exc, AuthenticationError):
        return 502, "Groq authentication failed. Check the API key."

    if isinstance(exc, RateLimitError):
        return 429, "Groq rate limit reached. Try again later."

    if isinstance(exc, APITimeoutError):
        return 504, "Groq request timed out. Try again."

    if isinstance(exc, APIConnectionError):
        return 503, "Unable to connect to Groq."

    if isinstance(exc, APIStatusError):
        return 502, "Groq returned an API error."

    return 502, "AI response generation failed. Check backend logs."
