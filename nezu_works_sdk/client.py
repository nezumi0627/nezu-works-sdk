"""Main client for LINE WORKS SDK."""

import logging
from pathlib import Path
from typing import Dict, Optional

from requests import Session

from nezu_works_sdk.auth import (
    AuthenticationService,
    CookieCredentials,
    PasswordCredentials,
    SavedCookieCredentials,
)
from nezu_works_sdk.config import config
from nezu_works_sdk.exceptions import AuthenticationError

logger = logging.getLogger(__name__)


class LineWorksClient:
    """
    Main client for interacting with LINE WORKS API.

    Authentication priority:
    1. cookies (if provided) - highest priority
    2. Saved cookies (if auto_load_cookies=True) - medium priority
    3. works_id + password - lowest priority

    Examples:
        >>> # Login with password
        >>> client = LineWorksClient(works_id="user@example", password="pass123")

        >>> # Login with cookies
        >>> client = LineWorksClient(cookies={"SESSION": "abc123"})

        >>> # Auto-load saved cookies
        >>> client = LineWorksClient(
        ...     works_id="user@example",
        ...     password="pass123",
        ...     auto_load_cookies=True
        ... )
    """

    def __init__(
        self,
        works_id: Optional[str] = None,
        password: Optional[str] = None,
        cookies: Optional[Dict[str, str]] = None,
        auto_load_cookies: bool = False,
        keep_login: bool = True,
        remember_id: bool = True,
        session: Optional[Session] = None,
        session_dir: Optional[Path] = None,
    ) -> None:
        """
        Initialize LINE WORKS client.

        Args:
            works_id: LINE WORKS ID
            password: Password for authentication
            cookies: Authentication cookies (highest priority)
            auto_load_cookies: Load saved cookies if available
            keep_login: Keep login session
            remember_id: Remember user ID
            session: Optional requests Session
            session_dir: Directory for session storage

        Raises:
            AuthenticationError: If authentication fails
        """
        self.works_id = works_id
        self._password = password
        self.session = session or Session()
        self.session_dir = session_dir or Path(config.SESSION_DIR)

        # Initialize authentication service
        self.auth_service = AuthenticationService(
            session=self.session,
            session_dir=self.session_dir,
        )

        # Store authentication state
        self._cookie_credentials: Optional[CookieCredentials] = None
        self._is_authenticated = False

        # Authenticate on initialization
        self._initial_authentication(
            cookies=cookies,
            auto_load_cookies=auto_load_cookies,
            keep_login=keep_login,
            remember_id=remember_id,
        )

    def _initial_authentication(
        self,
        cookies: Optional[Dict[str, str]],
        auto_load_cookies: bool,
        keep_login: bool,
        remember_id: bool,
    ) -> None:
        """
        Perform initial authentication with priority order.

        Args:
            cookies: Optional cookie dict
            auto_load_cookies: Whether to load saved cookies
            keep_login: Keep login flag
            remember_id: Remember ID flag
        """
        credentials_list = []

        # Priority 1: Provided cookies
        if cookies:
            credentials_list.append(
                CookieCredentials(cookies=cookies, works_id=self.works_id)
            )

        # Priority 2: Saved cookies
        if auto_load_cookies and self.works_id:
            cookie_path = self.auth_service._get_cookie_path(self.works_id)
            credentials_list.append(SavedCookieCredentials(file_path=cookie_path))

        # Priority 3: Password
        if self.works_id and self._password:
            credentials_list.append(
                PasswordCredentials(
                    works_id=self.works_id,
                    password=self._password,
                    keep_login=keep_login,
                    remember_id=remember_id,
                )
            )

        if not credentials_list:
            raise AuthenticationError(
                "No credentials provided. Please provide works_id + password or cookies."
            )

        # Authenticate
        try:
            self._cookie_credentials = self.auth_service.authenticate(credentials_list)
            self._is_authenticated = True
            logger.info(f"Authentication successful for {self.works_id or 'user'}")
        except AuthenticationError as e:
            logger.error(f"Authentication failed: {e}")
            raise

    @property
    def is_authenticated(self) -> bool:
        """Check if client is authenticated."""
        if not self._is_authenticated or not self._cookie_credentials:
            return False
        return self._cookie_credentials.is_valid()

    def authenticate(self) -> None:
        """
        Re-authenticate using stored credentials.

        Raises:
            AuthenticationError: If no password credentials available
        """
        if not self.works_id or not self._password:
            raise AuthenticationError(
                "Cannot re-authenticate: works_id and password required"
            )

        password_cred = PasswordCredentials(
            works_id=self.works_id,
            password=self._password,
        )

        self._cookie_credentials = self.auth_service.authenticate([password_cred])
        self._is_authenticated = True
        logger.info(f"Re-authentication successful for {self.works_id}")

    def refresh_session(self) -> bool:
        """
        Refresh session if expired.

        Returns:
            bool: True if refresh successful, False if re-authentication needed
        """
        if self.is_authenticated:
            return True

        if not self.works_id or not self._password:
            logger.warning("Cannot refresh: password credentials not available")
            return False

        try:
            password_cred = PasswordCredentials(
                works_id=self.works_id,
                password=self._password,
            )
            self._cookie_credentials = self.auth_service.refresh_session(password_cred)
            self._is_authenticated = True
            logger.info("Session refreshed successfully")
            return True
        except AuthenticationError as e:
            logger.error(f"Session refresh failed: {e}")
            return False

    def logout(self) -> None:
        """Logout and clear session."""
        self.auth_service.logout()
        self._cookie_credentials = None
        self._is_authenticated = False
        logger.info("Logged out successfully")

    def get_cookies(self) -> Dict[str, str]:
        """
        Get current authentication cookies.

        Returns:
            Dict[str, str]: Current cookies
        """
        return self.auth_service.get_cookies_dict()

    def get_cookie_string(self) -> str:
        """
        Get cookies as header string.

        Returns:
            str: Cookie header string
        """
        return self.auth_service.get_cookie_string()

    def save_cookies(self) -> None:
        """Save current cookies to file."""
        if self._cookie_credentials and self.works_id:
            cookie_path = self.auth_service._get_cookie_path(self.works_id)
            self._cookie_credentials.save_to_file(cookie_path)
            logger.info(f"Cookies saved for {self.works_id}")

    def __enter__(self) -> "LineWorksClient":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.logout()

    def __repr__(self) -> str:
        """String representation."""
        status = "authenticated" if self.is_authenticated else "not authenticated"
        return f"LineWorksClient(works_id={self.works_id!r}, {status})"
