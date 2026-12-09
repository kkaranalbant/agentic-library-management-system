from argon2 import PasswordHasher
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.core.database import get_db
from app.exception.exceptions import AuthenticationUnavailable, UsernameAlreadyRegistered
from app.model.models import User
from app.repo import user_repo
from app.schema.auth_schemas import CurrentUser
from app.schema.user_schemas import UserRegisterRequest

password_hasher = PasswordHasher()


def register_user(request: UserRegisterRequest) -> CurrentUser:
    user = User(username=request.username, password_hash=password_hasher.hash(request.password))
    try:
        with get_db() as db, db.begin():
            user_repo.add_user(db, user)
            db.flush()
            return CurrentUser(id=user.id, username=user.username)
    except IntegrityError as ex:
        if getattr(ex.orig, "sqlstate", None) == "23505":
            raise UsernameAlreadyRegistered("Username is already registered.") from ex
        raise AuthenticationUnavailable() from ex
    except SQLAlchemyError as ex:
        raise AuthenticationUnavailable() from ex
