"""Credential models for authentication."""

import json
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional

from pydantic import BaseModel, Field, field_validator

from nezu_works_sdk.config import config
from nezu_works_sdk.exceptions import CookieError, InvalidCredentialsError


class Credentials(ABC, BaseModel):
    """Abstract base class for all credential types."""

    class Config:
        """Pydantic configuration."""

        arbitrary_types_allowed = True
        frozen = False

    @abstractmethod
    def is_valid(self) -> bool:
        """Check if credentials are valid."""
        pass

    @abstractmethod
    def get_priority(self) -> int:
        """Get priority level (higher = more priority)."""
        pass


class PasswordCredentials(Credentials):
    """Credentials using works_id and password."""

    works_id: str = Field(..., min_length=1, description="LINE WORKS ID")
    password: str = Field(..., min_length=1, description="Password", repr=False)
    keep_login: bool = Field(default=True, description="Keep login session")
    remember_id: bool = Field(default=True, description="Remember ID")

    @field_validator("works_id", "password")
    @classmethod
    def validate_not_empty(cls, v: str) -> str:
        """Validate that fields are not empty."""
        if not v or not v.strip():
            raise InvalidCredentialsError("Credentials cannot be empty")
        return v.strip()

    def is_valid(self) -> bool:
        """Check if password credentials are valid."""
        return bool(self.works_id and self.password)

    def get_priority(self) -> int:
        """Password credentials have lowest priority."""
        return 1

    def to_login_data(self) -> Dict[str, str]:
        """Convert to login request data."""
        return {
            "accessUrl": "",
            "inputId": self.works_id,
            "password": self.password,
            "keepLogin": "Y" if self.keep_login else "N",
            "rememberId": "Y" if self.remember_id else "N",
        }


class CookieCredentials(Credentials):
    """Credentials using authentication cookies."""

    cookies: Dict[str, str] = Field(
        ..., min_length=1, description="Authentication cookies"
    )
    expires_at: Optional[datetime] = Field(
        default=None, description="Cookie expiration time"
    )
    works_id: Optional[str] = Field(
        default=None, description="Associated works_id for identification"
    )

    @field_validator("cookies")
    @classmethod
    def validate_cookies(cls, v: Dict[str, str]) -> Dict[str, str]:
        """Validate that cookies are not empty."""
        if not v:
            raise CookieError("Cookies cannot be empty")
        return v

    def is_valid(self) -> bool:
        """Check if cookies are valid and not expired."""
        if not self.cookies:
            return False

        if self.expires_at is None:
            return True

        return datetime.now() < self.expires_at

    def get_priority(self) -> int:
        """Cookie credentials have highest priority."""
        return 3

    def is_expired(self) -> bool:
        """Check if cookies have expired."""
        if self.expires_at is None:
            return False
        return datetime.now() >= self.expires_at

    def extend_expiry(self, days: int = None) -> None:
        """Extend cookie expiry time."""
        if days is None:
            days = config.COOKIE_EXPIRY_DAYS
        self.expires_at = datetime.now() + timedelta(days=days)

    def to_dict(self) -> Dict[str, any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "cookies": self.cookies,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "works_id": self.works_id,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, any]) -> "CookieCredentials":
        """Create CookieCredentials from dictionary."""
        expires_at = None
        if data.get("expires_at"):
            expires_at = datetime.fromisoformat(data["expires_at"])

        return cls(
            cookies=data["cookies"],
            expires_at=expires_at,
            works_id=data.get("works_id"),
        )

    def save_to_file(self, file_path: Path) -> None:
        """Save cookies to JSON file."""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, "w", encoding="utf-8") as f:
                json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        except Exception as e:
            raise CookieError("Failed to save cookies to file", str(e))

    @classmethod
    def load_from_file(cls, file_path: Path) -> Optional["CookieCredentials"]:
        """Load cookies from JSON file."""
        if not file_path.exists():
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return cls.from_dict(data)
        except Exception as e:
            raise CookieError("Failed to load cookies from file", str(e))


class SavedCookieCredentials(Credentials):
    """Credentials loaded from saved cookie file."""

    file_path: Path = Field(..., description="Path to cookie file")
    _loaded_credentials: Optional[CookieCredentials] = None

    def is_valid(self) -> bool:
        """Check if saved cookies exist and are valid."""
        self._load_if_needed()
        return (
            self._loaded_credentials is not None and self._loaded_credentials.is_valid()
        )

    def get_priority(self) -> int:
        """Saved cookies have medium priority."""
        return 2

    def _load_if_needed(self) -> None:
        """Load credentials from file if not already loaded."""
        if self._loaded_credentials is None:
            self._loaded_credentials = CookieCredentials.load_from_file(self.file_path)

    def get_credentials(self) -> Optional[CookieCredentials]:
        """Get the loaded cookie credentials."""
        self._load_if_needed()
        return self._loaded_credentials
