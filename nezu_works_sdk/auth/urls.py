"""Authentication URL definitions."""

from urllib.parse import urljoin

from nezu_works_sdk.config import config


class AuthURL:
    """Authentication endpoint URLs for LINE WORKS."""

    HOST = config.AUTH_HOST
    LOGIN = urljoin(HOST, "/login/login")
    LOGIN_PROCESS_V2 = urljoin(HOST, "/login/loginProcessV2")

    @classmethod
    def get_login_url(cls) -> str:
        """Get the login page URL."""
        return cls.LOGIN

    @classmethod
    def get_login_process_url(cls) -> str:
        """Get the login process URL."""
        return cls.LOGIN_PROCESS_V2
