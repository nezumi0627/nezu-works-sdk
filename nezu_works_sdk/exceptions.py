"""Custom exceptions for Nezu Works SDK."""

from typing import Optional


class NezuWorksError(Exception):
    """Base exception for all Nezu Works SDK errors."""

    def __init__(self, message: str, details: Optional[str] = None) -> None:
        self.message = message
        self.details = details
        super().__init__(self.message)

    def __str__(self) -> str:
        if self.details:
            return f"{self.message}: {self.details}"
        return self.message


class AuthenticationError(NezuWorksError):
    """Base exception for authentication-related errors."""


class InvalidCredentialsError(AuthenticationError):
    """Raised when credentials are invalid or malformed."""


class LoginFailedError(AuthenticationError):
    """Raised when login attempt fails."""


class SessionExpiredError(AuthenticationError):
    """Raised when session has expired."""


class CookieError(AuthenticationError):
    """Raised when there's an issue with cookies."""


class NetworkError(NezuWorksError):
    """Raised when network request fails."""


class ConfigurationError(NezuWorksError):
    """Raised when configuration is invalid."""
