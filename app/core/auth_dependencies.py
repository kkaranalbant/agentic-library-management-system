from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.schema.auth_schemas import CurrentUser
from app.service.auth_service import resolve_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/token")


def get_current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> CurrentUser:
    return resolve_token(token)


AuthenticatedUser = Annotated[CurrentUser, Depends(get_current_user)]
