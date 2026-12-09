from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.core.auth_dependencies import AuthenticatedUser
from app.schema.auth_schemas import CurrentUser, TokenResponse
from app.schema.user_schemas import UserRegisterRequest
from app.service.auth_service import issue_token
from app.service.user_service import register_user

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=CurrentUser, status_code=201)
def register(body: UserRegisterRequest) -> CurrentUser:
    return register_user(body)


@router.post("/token", response_model=TokenResponse)
def login(form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> TokenResponse:
    return issue_token(form.username, form.password)


@router.get("/me", response_model=CurrentUser)
def me(user: AuthenticatedUser) -> CurrentUser:
    return user
