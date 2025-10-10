"""
Nezu Works SDK - LINE WORKS API Client Library.

A Python SDK for interacting with LINE WORKS services with easy authentication
and session management.

Basic Usage:
    >>> from nezu_works_sdk import LineWorksClient
    >>> client = LineWorksClient(
    ...     works_id="user@example.com",
    ...     password="your_password"
    ... )
    >>> print(client.is_authenticated)
    True

Authentication Methods:
    1. Password authentication
    2. Cookie authentication
    3. Saved cookie authentication (auto-load)

Example:
    >>> # Password authentication
    >>> client = LineWorksClient(
    ...     works_id="user@example.com",
    ...     password="password123"
    ... )

    >>> # Cookie authentication
    >>> cookies = {"NEO_SES": "xxx", "NEO_CHK": "yyy"}
    >>> client = LineWorksClient(cookies=cookies)

    >>> # Auto-load saved cookies
    >>> client = LineWorksClient(
    ...     works_id="user@example.com",
    ...     password="password123",
    ...     auto_load_cookies=True
    ... )
"""

from nezu_works_sdk.client import LineWorksClient
from nezu_works_sdk.config import Config, config
from nezu_works_sdk.exceptions import (
    AuthenticationError,
    ConfigurationError,
    CookieError,
    InvalidCredentialsError,
    LoginFailedError,
    NetworkError,
    NezuWorksError,
    SessionExpiredError,
)

# Version info
__version__ = "0.1.0"
__author__ = "nezumi0627"

# Public API
__all__ = [
    # Main client
    "LineWorksClient",
    # Configuration
    "Config",
    "config",
    # Exceptions
    "NezuWorksError",
    "AuthenticationError",
    "InvalidCredentialsError",
    "LoginFailedError",
    "SessionExpiredError",
    "CookieError",
    "NetworkError",
    "ConfigurationError",
    # Version
    "__version__",
]
