import base64
import hashlib
import hmac
import time
from typing import Optional

from .config import settings


SEP = ":"


def hash_password(password: str) -> str:
    return hashlib.sha256(f"{settings.auth_secret}{SEP}{password}".encode()).hexdigest()


def verify_password(password: str, password_hash: str) -> bool:
    return hmac.compare_digest(hash_password(password), password_hash)


def create_token(parent_id: int, expire_minutes: Optional[int] = None) -> str:
    exp = int(time.time()) + 60 * (expire_minutes or settings.token_expire_minutes)
    payload = f"{parent_id}{SEP}{exp}"
    sig = hmac.new(settings.auth_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
    raw = f"{payload}{SEP}{sig}".encode()
    return base64.urlsafe_b64encode(raw).decode()


def parse_token(token: str) -> Optional[int]:
    try:
        raw = base64.urlsafe_b64decode(token.encode()).decode()
        parent_id_str, exp_str, sig = raw.split(SEP)
        payload = f"{parent_id_str}{SEP}{exp_str}"
        expect = hmac.new(settings.auth_secret.encode(), payload.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expect):
            return None
        if int(exp_str) < int(time.time()):
            return None
        return int(parent_id_str)
    except Exception:
        return None
