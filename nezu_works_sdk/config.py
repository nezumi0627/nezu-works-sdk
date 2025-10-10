"""Configuration constants for Nezu Works SDK."""

from typing import Dict


class Config:
    """Configuration class for LINE WORKS SDK."""

    # API Endpoints
    AUTH_HOST = "https://auth.worksmobile.com"
    STORAGE_HOST = "https://storage.worksmobile.com"

    # Session Settings
    SESSION_DIR = ".nezu_works_sessions"
    COOKIE_FILENAME = "cookies.json"
    COOKIE_EXPIRY_DAYS = 30

    # Default Headers
    DEFAULT_HEADERS: Dict[str, str] = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "ja,en-US;q=0.9,en;q=0.8",
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        "X-Requested-With": "XMLHttpRequest",
    }

    # Request Settings
    REQUEST_TIMEOUT = 30
    MAX_RETRIES = 3


# Export singleton instance
config = Config()
