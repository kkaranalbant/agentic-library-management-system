import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import SQLAlchemyError

from app.core.auth_dependencies import AuthenticatedUser, unauthorized
from app.core.jwt_security import create_access_token
from app.exception.exceptions import UserException
from app.schema.auth_schemas import CurrentUser, TokenResponse
from app.schema.user_schemas import UserRegisterRequest
from app.service.auth_service import authenticate_user
from app.service.user_service import register_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=CurrentUser, status_code=201)
def register(body: UserRegisterRequest) -> CurrentUser:
    try:
        return register_user(body)
    except UserException as ex:
        raise HTTPException(status_code=409, detail=str(ex)) from ex
    except SQLAlchemyError as ex:
        logger.exception("Registration failed")
        raise HTTPException(status_code=503, detail="Authentication service unavailable.") from ex


@router.post("/token", response_model=TokenResponse)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> TokenResponse:
    if len(form.username) > 128 or len(form.password) > 128:
        raise unauthorized()
    try:
        user = authenticate_user(form.username, form.password)
    except SQLAlchemyError as ex:
        logger.exception("Login failed")
        raise HTTPException(status_code=503, detail="Authentication service unavailable.") from ex
    if user is None:
        raise unauthorized()
    return TokenResponse(access_token=create_access_token(user.id))


@router.get("/me", response_model=CurrentUser)
def me(user: AuthenticatedUser) -> CurrentUser:
    return user
