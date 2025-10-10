"""Authentication service for LINE WORKS."""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, List

import requests
from requests import Response, Session

from nezu_works_sdk.auth.credentials import (
    Credentials,
    CookieCredentials,
    PasswordCredentials,
    SavedCookieCredentials,
)
from nezu_works_sdk.auth.urls import AuthURL
from nezu_works_sdk.config import config
from nezu_works_sdk.exceptions import (
    AuthenticationError,
    LoginFailedError,
    NetworkError,
    SessionExpiredError,
)

logger = logging.getLogger(__name__)


class AuthenticationService:
    """Service for handling LINE WORKS authentication."""

    def __init__(
        self,
        session: Optional[Session] = None,
        session_dir: Optional[Path] = None,
    ) -> None:
        """
        Initialize authentication service.

        Args:
            session: Optional requests Session to use
            session_dir: Directory for storing session data
        """
        self.session = session or Session()
        self.session_dir = session_dir or Path(config.SESSION_DIR)
        self._setup_session()

    def _setup_session(self) -> None:
        """Setup session with default headers."""
        self.session.headers.update(config.DEFAULT_HEADERS)

    def _get_cookie_path(self, works_id: str) -> Path:
        """Get path for cookie file."""
        user_dir = self.session_dir / works_id
        return user_dir / config.COOKIE_FILENAME

    def authenticate(
        self,
        credentials_list: List[Credentials],
    ) -> CookieCredentials:
        """
        Authenticate using provided credentials with priority order.

        Priority:
        1. CookieCredentials (highest)
        2. SavedCookieCredentials
        3. PasswordCredentials (lowest)

        Args:
            credentials_list: List of credentials to try

        Returns:
            CookieCredentials: Valid authenticated cookies

        Raises:
            AuthenticationError: If all authentication attempts fail
        """
        # Sort by priority (highest first)
        sorted_creds = sorted(
            credentials_list, key=lambda c: c.get_priority(), reverse=True
        )

        errors: List[str] = []

        for cred in sorted_creds:
            try:
                if isinstance(cred, CookieCredentials):
                    return self._authenticate_with_cookies(cred)

                elif isinstance(cred, SavedCookieCredentials):
                    cookie_cred = cred.get_credentials()
                    if cookie_cred and cookie_cred.is_valid():
                        return self._authenticate_with_cookies(cookie_cred)
                    errors.append("Saved cookies invalid or expired")

                elif isinstance(cred, PasswordCredentials):
                    return self._authenticate_with_password(cred)

            except AuthenticationError as e:
                errors.append(f"{type(cred).__name__}: {e.message}")
                logger.warning(f"Authentication failed with {type(cred).__name__}: {e}")
                continue

        # All authentication methods failed
        error_msg = "; ".join(errors) if errors else "No valid credentials provided"
        raise AuthenticationError(f"Authentication failed: {error_msg}")

    def _authenticate_with_cookies(
        self,
        cookie_cred: CookieCredentials,
    ) -> CookieCredentials:
        """
        Authenticate using cookie credentials.

        Args:
            cookie_cred: Cookie credentials to use

        Returns:
            CookieCredentials: Validated cookie credentials

        Raises:
            SessionExpiredError: If cookies are expired or invalid
        """
        if not cookie_cred.is_valid():
            raise SessionExpiredError("Cookies are expired or invalid")

        # Apply cookies to session
        self.session.cookies.clear()
        self.session.cookies.update(cookie_cred.cookies)

        # Verify cookies by making a test request (you can customize this)
        # For now, we just return the credentials if they're valid
        logger.info("Authentication successful with cookies")
        return cookie_cred

    def _authenticate_with_password(
        self,
        password_cred: PasswordCredentials,
    ) -> CookieCredentials:
        """
        Authenticate using password credentials.

        Args:
            password_cred: Password credentials

        Returns:
            CookieCredentials: New cookie credentials from login

        Raises:
            LoginFailedError: If login fails
            NetworkError: If network request fails
        """
        logger.info(f"Attempting login for works_id: {password_cred.works_id}")

        # Clear existing cookies
        self.session.cookies.clear()

        try:
            # Step 1: Access login page to get initial cookies
            self._access_login_page()

            # Step 2: Perform login
            response = self._perform_login(password_cred)

            # Step 3: Extract and validate cookies
            cookies = self._extract_cookies(response)

            # Create cookie credentials
            cookie_cred = CookieCredentials(
                cookies=cookies,
                expires_at=datetime.now() + timedelta(days=config.COOKIE_EXPIRY_DAYS),
                works_id=password_cred.works_id,
            )

            # Save cookies
            self._save_cookies(cookie_cred, password_cred.works_id)

            logger.info(f"Login successful for works_id: {password_cred.works_id}")
            return cookie_cred

        except requests.RequestException as e:
            raise NetworkError("Network error during login", str(e))

    def _access_login_page(self) -> None:
        """Access login page to initialize session."""
        try:
            response = self.session.get(
                AuthURL.get_login_url(),
                timeout=config.REQUEST_TIMEOUT,
            )
            response.raise_for_status()
        except requests.RequestException as e:
            raise NetworkError("Failed to access login page", str(e))

    def _perform_login(self, password_cred: PasswordCredentials) -> Response:
        """
        Perform login POST request.

        Args:
            password_cred: Password credentials

        Returns:
            Response: Login response

        Raises:
            LoginFailedError: If login fails
        """
        try:
            response = self.session.post(
                AuthURL.get_login_process_url(),
                data=password_cred.to_login_data(),
                timeout=config.REQUEST_TIMEOUT,
                allow_redirects=False,
            )
            response.raise_for_status()

            # Check response for login success
            if response.status_code == 200:
                json_data = response.json()

                # Check for accessUrl indicating success
                if json_data.get("accessUrl"):
                    return response

                # Check for error messages
                error_msg = json_data.get("message", "Unknown error")
                raise LoginFailedError(f"Login failed: {error_msg}")

            return response

        except requests.HTTPError as e:
            raise LoginFailedError(f"HTTP error during login: {e.response.status_code}")
        except requests.RequestException as e:
            raise NetworkError("Network error during login", str(e))

    def _extract_cookies(self, response: Response) -> Dict[str, str]:
        """
        Extract cookies from response.

        Args:
            response: HTTP response

        Returns:
            Dict[str, str]: Cookie dictionary
        """
        cookies = dict(self.session.cookies)

        if not cookies:
            raise LoginFailedError("No cookies received after login")

        return cookies

    def _save_cookies(self, cookie_cred: CookieCredentials, works_id: str) -> None:
        """
        Save cookies to file.

        Args:
            cookie_cred: Cookie credentials to save
            works_id: Works ID for organizing cookies
        """
        try:
            cookie_path = self._get_cookie_path(works_id)
            cookie_cred.save_to_file(cookie_path)
            logger.info(f"Cookies saved to {cookie_path}")
        except Exception as e:
            # Don't fail authentication if save fails
            logger.warning(f"Failed to save cookies: {e}")

    def load_saved_cookies(self, works_id: str) -> Optional[CookieCredentials]:
        """
        Load saved cookies for a works_id.

        Args:
            works_id: Works ID to load cookies for

        Returns:
            Optional[CookieCredentials]: Loaded cookies if valid, None otherwise
        """
        cookie_path = self._get_cookie_path(works_id)

        try:
            cookie_cred = CookieCredentials.load_from_file(cookie_path)
            if cookie_cred and cookie_cred.is_valid():
                logger.info(f"Loaded valid cookies for {works_id}")
                return cookie_cred
            else:
                logger.info(f"Saved cookies for {works_id} are expired or invalid")
                return None
        except Exception as e:
            logger.warning(f"Failed to load cookies for {works_id}: {e}")
            return None

    def refresh_session(
        self,
        password_cred: PasswordCredentials,
    ) -> CookieCredentials:
        """
        Refresh session by re-authenticating with password.

        Args:
            password_cred: Password credentials for re-authentication

        Returns:
            CookieCredentials: New cookie credentials
        """
        logger.info("Refreshing session")
        return self._authenticate_with_password(password_cred)

    def logout(self) -> None:
        """Clear session and cookies."""
        self.session.cookies.clear()
        logger.info("Logged out and cleared session")

    def get_cookies_dict(self) -> Dict[str, str]:
        """Get current session cookies as dictionary."""
        return dict(self.session.cookies)

    def get_cookie_string(self) -> str:
        """Get current cookies as cookie header string."""
        return "; ".join(f"{k}={v}" for k, v in self.session.cookies.items())
