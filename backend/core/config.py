import os
from dotenv import load_dotenv

# Load environment variables from the root .env file
load_dotenv()

class Settings:
    """
    Central configuration for the Task & Notes Agent.
    """

    # LLM configuration
    LLM_PROVIDER: str = os.getenv(
        "LLM_PROVIDER", "Gemini"
    )

    GEMINI_API_KEY: str = os.getenv(
        "GEMINI_API_KEY", ""
    )

    GEMINI_MODEL: str = os.getenv(
        "GEMINI_MODEL", "gemini-2.5-flash"
    )

    # Agent configuration
    MAX_STEPS: int = int(
        os.getenv("MAX_STEPS", "4")
    )

    # API configuration
    API_HOST: str = os.getenv(
        "API_HOST", "127.0.0.1"
    )

    API_PORT: int = int(
        os.getenv("API_PORT", "8000")
    )

# Create a shared settings object
settings = Settings()

# Basic configuration validation
if settings.MAX_STEPS < 1:
    raise ValueError("MAX_STEPS must be at least 1.")

if settings.LLM_PROVIDER not in ("mock", "gemini"):
    raise ValueError(
        "LLM_PROVIDER must be either 'mock' or 'gemini'."
    )

if (
    settings.LLM_PROVIDER == "gemini"
    and not settings.GEMINI_API_KEY.strip()
):
    raise ValueError(
        "GEMINI_API_KEY is required when using Gemini."
    )