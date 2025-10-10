"""
Example: LINE WORKS login with works_id/password and cookie persistence.

This example demonstrates how to:
  1. Authenticate with works_id and password.
  2. Save session cookies to a local file.
  3. Automatically reuse saved cookies for future sessions.
"""

import json
import logging
import os
from nezu_works_sdk import LineWorksClient, AuthenticationError

COOKIE_FILE = "cookies.json"


def load_cookies() -> dict | None:
    """Load saved cookies from a local JSON file."""
    if not os.path.exists(COOKIE_FILE):
        return None
    with open(COOKIE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_cookies(cookies: dict) -> None:
    """Save cookies to a local JSON file."""
    with open(COOKIE_FILE, "w", encoding="utf-8") as file:
        json.dump(cookies, file, ensure_ascii=False, indent=2)


def main() -> None:
    """Authenticate with LINE WORKS and persist session cookies."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
    )

    print("=" * 60)
    print("LINE WORKS SDK - Login Example")
    print("=" * 60)

    cookies = load_cookies()
    client = None

    try:
        if cookies:
            client = LineWorksClient(cookies=cookies)
            print("Authenticated using saved cookies.")
        else:
            client = LineWorksClient(
                works_id="your-works-id@example.com",
                password="your-password",
            )
            print("Authenticated using works_id and password.")

            save_cookies(client.get_cookies())
            print(f"Cookies saved to: {COOKIE_FILE}")

        print(f"Authenticated: {client.is_authenticated}")
        print(f"Session directory: {client.session_dir}")

        # Example usage:
        # client.send_message(...)

        client.logout()
        print("Logged out successfully.")

    except AuthenticationError as error:
        logging.error(f"Authentication failed: {error}")
    except Exception as error:
        logging.exception(f"Unexpected error: {error}")
    finally:
        print("=" * 60)
        print("Example completed.")
        print("=" * 60)


if __name__ == "__main__":
    main()
