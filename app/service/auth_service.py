from argon2.exceptions import InvalidHashError, VerificationError

from app.core.database import get_db
from app.repo import user_repo
from app.schema.auth_schemas import CurrentUser
from app.service.user_service import password_hasher

DUMMY_HASH = password_hasher.hash("dummy-value-not-a-user-password")


def authenticate_user(username: str, password: str) -> CurrentUser | None:
    with get_db() as db:
        user = user_repo.get_user_by_username(db, username)
        hash_to_verify = user.password_hash if user else DUMMY_HASH
        try:
            valid = password_hasher.verify(hash_to_verify, password)
        except VerificationError, InvalidHashError:
            return None
        if not valid or user is None:
            return None
        return CurrentUser(id=user.id, username=user.username)


def get_authenticated_user(user_id: int) -> CurrentUser | None:
    with get_db() as db:
        user = user_repo.get_user_by_id(db, user_id)
        return CurrentUser(id=user.id, username=user.username) if user else None
