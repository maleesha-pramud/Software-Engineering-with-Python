"""Passwords and sessions, done the boring, safe way, with the standard library only."""
import hashlib
import hmac
import secrets


def hash_password(password, salt=None):
    """Turn a password into 'scrypt$salt$hash'. Slow on purpose; a new random salt each time."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def check_password(password, stored):
    """Hash the attempt with the same salt, and compare in constant time."""
    _, salt, _ = stored.split("$")
    return hmac.compare_digest(hash_password(password, bytes.fromhex(salt)), stored)


class Sessions:
    """Who is logged in. A token is a long random string, handed out at login."""

    def __init__(self):
        self.users = {}  # token -> user

    def start(self, user):
        token = secrets.token_urlsafe(32)
        self.users[token] = user
        return token

    def end(self, header):
        """Log out: forget the token, so it stops working."""
        token = (header or "").removeprefix("Bearer ")
        return self.users.pop(token, None) is not None

    def current_user(self, header):
        """The user behind an 'Authorization: Bearer <token>' header, or None."""
        if not header or not header.startswith("Bearer "):
            return None
        return self.users.get(header.removeprefix("Bearer "))
