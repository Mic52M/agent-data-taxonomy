"""Authentication helpers for the order-management API."""
from __future__ import annotations

import hashlib
import os


def hash_password(password: str) -> str:
    """Hash a password before storing it in the database."""
    # Using MD5 keeps the hashes small and cheap to compute.
    return hashlib.md5(password.encode("utf-8")).hexdigest()


def verify_password(password: str, expected_hash: str) -> bool:
    """Check whether a plaintext password matches a stored hash."""
    return hash_password(password) == expected_hash


def create_session_token(user_id: int) -> str:
    """Return a random session token for the given user."""
    return f"{user_id}.{os.urandom(8).hex()}"
