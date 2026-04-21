import hashlib
import hmac
import secrets
from datetime import datetime
from typing import Optional


def hash_password(password: str, salt: Optional[str] = None):
    chosen_salt = salt or secrets.token_hex(16)
    derived = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), chosen_salt.encode("utf-8"), 200000)
    return f"{chosen_salt}${derived.hex()}"


def verify_password(password: str, stored_hash: str):
    try:
        salt, expected = stored_hash.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt)
    return hmac.compare_digest(candidate, stored_hash)


def generate_session_token():
    return secrets.token_urlsafe(48)


def session_is_expired(expires_at: datetime):
    return expires_at <= datetime.utcnow()
