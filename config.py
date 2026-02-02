"""
Configuration management for Twitter Daily Digest.
Loads and validates environment variables.
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables from .env file
load_dotenv()

class Config:
    """Configuration container for the application."""

    # Project paths
    PROJECT_DIR = Path(__file__).parent
    DATA_DIR = PROJECT_DIR / "data"
    LOGS_DIR = PROJECT_DIR / "logs"

    # Ensure directories exist
    DATA_DIR.mkdir(exist_ok=True)
    LOGS_DIR.mkdir(exist_ok=True)

    # Session and state files
    SESSION_FILE = DATA_DIR / "session.json"
    LAST_RUN_FILE = DATA_DIR / "last_run.json"
    LOG_FILE = LOGS_DIR / "digest.log"

    # Google Gemini API
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

    # Gmail SMTP
    GMAIL_ADDRESS = os.getenv("GMAIL_ADDRESS")
    GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")

    # Email settings
    RECIPIENT_EMAIL = os.getenv("RECIPIENT_EMAIL")

    # Digest settings
    DIGEST_TIME = os.getenv("DIGEST_TIME", "08:00")
    MAX_TWEETS = int(os.getenv("MAX_TWEETS", "100"))
    LOOKBACK_HOURS = int(os.getenv("LOOKBACK_HOURS", "24"))

    @classmethod
    def validate(cls):
        """Validate that all required configuration is present."""
        errors = []

        if not cls.GOOGLE_API_KEY:
            errors.append("GOOGLE_API_KEY is not set")

        if not cls.GMAIL_ADDRESS:
            errors.append("GMAIL_ADDRESS is not set")

        if not cls.GMAIL_APP_PASSWORD:
            errors.append("GMAIL_APP_PASSWORD is not set")

        if not cls.RECIPIENT_EMAIL:
            errors.append("RECIPIENT_EMAIL is not set")

        if errors:
            error_msg = "Configuration errors:\n  - " + "\n  - ".join(errors)
            error_msg += "\n\nPlease copy .env.example to .env and fill in your credentials."
            raise ValueError(error_msg)

        return True
