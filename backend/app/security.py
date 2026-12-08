from datetime import datetime, timedelta, timezone
import jwt
from pwdlib import PasswordHash
from app.config import get_settings

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("not-a-real-user-password")

def hash_password(password: str) -> str:
    return password_hash.hash(password)

def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)

def create_access_token(user_id: int) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.access_token_minutes), "iss": "fintrack", "aud": "fintrack-api"},
        settings.jwt_secret.get_secret_value(), algorithm="HS256")

def decode_access_token(token: str) -> int:
    payload = jwt.decode(token, get_settings().jwt_secret.get_secret_value(), algorithms=["HS256"],
                         issuer="fintrack", audience="fintrack-api",
                         options={"require": ["sub", "iat", "exp", "iss", "aud"]})
    user_id = int(payload["sub"])
    if user_id <= 0:
        raise ValueError("Invalid user")
    return user_id
