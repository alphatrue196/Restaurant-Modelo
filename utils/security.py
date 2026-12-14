import hashlib
import os


def generate_salt() -> str:
    """Generates a secure 16-byte hex salt."""
    return os.urandom(16).hex()


def hash_password(password: str, salt: str) -> str:
    """Hashes password with SHA-256 and PBKDF2 (100,000 iterations)."""
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000
    ).hex()


def verify_password(password: str, salt: str, expected_hash: str) -> bool:
    """Verifies that provided password matches salted PBKDF2 hash."""
    computed = hash_password(password, salt)
    return hashlib.sha256(computed.encode()).digest() == hashlib.sha256(expected_hash.encode()).digest()
