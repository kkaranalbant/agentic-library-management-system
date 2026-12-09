from argon2.exceptions import InvalidHashError, VerificationError
from jwt.exceptions import InvalidTokenError
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import get_db
from app.core.jwt_security import create_access_token, decode_access_token
from app.exception.exceptions import AuthenticationUnavailable, InvalidCredentials
from app.repo import user_repo
from app.schema.auth_schemas import CurrentUser, TokenResponse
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


def issue_token(username: str, password: str) -> TokenResponse:
    if len(username) > 128 or len(password) > 128:
        raise InvalidCredentials()
    try:
        user = authenticate_user(username, password)
    except SQLAlchemyError as ex:
        raise AuthenticationUnavailable() from ex
    if user is None:
        raise InvalidCredentials()
    return TokenResponse(access_token=create_access_token(user.id))


def resolve_token(token: str) -> CurrentUser:
    try:
        user = get_authenticated_user(decode_access_token(token))
    except InvalidTokenError as ex:
        raise InvalidCredentials() from ex
    except SQLAlchemyError as ex:
        raise AuthenticationUnavailable() from ex
    if user is None:
        raise InvalidCredentials()
    return user
