import os
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv
from jwt.exceptions import InvalidTokenError

load_dotenv()
ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = 30
ISSUER = "library-api"
AUDIENCE = "library-client"


def secret_key() -> str:
    secret = os.environ.get("JWT_SECRET_KEY", "")
    if len(secret.encode("utf-8")) < 32:
        raise RuntimeError(
            "Set JWT_SECRET_KEY to a securely generated secret of at least 32 bytes."
        )
    return secret


def create_access_token(user_id: int) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "iat": now,
            "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
            "iss": ISSUER,
            "aud": AUDIENCE,
        },
        secret_key(),
        algorithm=ALGORITHM,
    )


def decode_access_token(token: str) -> int:
    payload = jwt.decode(
        token,
        secret_key(),
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        audience=AUDIENCE,
        options={"require": ["sub", "iat", "exp", "iss", "aud"]},
    )
    try:
        user_id = int(payload["sub"])
        if user_id <= 0:
            raise ValueError
    except (TypeError, ValueError) as ex:
        raise InvalidTokenError("Invalid token subject") from ex
    return user_id
