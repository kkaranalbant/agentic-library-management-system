from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jwt.exceptions import InvalidTokenError
from sqlalchemy.exc import SQLAlchemyError

from app.core.jwt_security import decode_access_token
from app.exception.exceptions import UserException
from app.schema.auth_schemas import CurrentUser
from app.service.auth_service import get_authenticated_user

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid or expired credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> CurrentUser:
    try:
        user_id = decode_access_token(token)
    except InvalidTokenError as ex:
        raise unauthorized() from ex
    try:
        user = get_authenticated_user(user_id)
    except (UserException, SQLAlchemyError) as ex:
        raise HTTPException(status_code=503, detail="Authentication service unavailable.") from ex
    if user is None:
        raise unauthorized()
    return user


AuthenticatedUser = Annotated[CurrentUser, Depends(get_current_user)]
