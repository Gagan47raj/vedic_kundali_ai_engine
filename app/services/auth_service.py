"""Authentication service: registration and login."""

from fastapi import HTTPException, status
from pymongo.errors import DuplicateKeyError

from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.repositories.user_repo import UserRepository
from app.schemas.auth import (
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)


class AuthService:
    """Orchestrates user registration and login."""

    def __init__(self, user_repo: UserRepository) -> None:
        self._user_repo = user_repo

    async def register(
        self, request: UserRegisterRequest
    ) -> UserResponse:
        """Register a new user.

        Raises HTTPException(409) if the email already exists.
        """
        try:
            doc = await self._user_repo.create_user(
                email=request.email,
                password_hash=hash_password(request.password),
            )
        except DuplicateKeyError:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists.",
            )

        return UserResponse(
            user_id=doc["user_id"],
            email=doc["email"],
        )

    async def login(self, request: UserLoginRequest) -> TokenResponse:
        """Validate credentials and return a JWT token.

        Raises HTTPException(401) if credentials are invalid.
        """
        doc = await self._user_repo.find_by_email(request.email)
        if doc is None or not verify_password(
            request.password, doc["password_hash"]
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = create_access_token(
            user_id=doc["user_id"],
            email=doc["email"],
        )
        return TokenResponse(
            access_token=token,
            user_id=doc["user_id"],
        )