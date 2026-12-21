"""Authentication utilities.

Phase 10.4: JWT-based authentication with development fallback.
"""

from dataclasses import dataclass

import jwt
from fastapi import Header, HTTPException, status

from app.core.config import get_settings
from app.core.security import decode_access_token


@dataclass(frozen=True)
class AuthenticatedUser:
    """The authenticated user's identity."""
    user_id: str
    email: str | None
    is_authenticated: bool = True


async def get_authenticated_user(
    x_user_id: str | None = Header(default=None, alias="X-User-ID"),
    authorization: str | None = Header(default=None),
) -> AuthenticatedUser:
    """Extract the authenticated user from the request.

    Priority:
    1. Authorization: Bearer <token> (JWT validation)
    2. X-User-ID header (only when ALLOW_DEV_AUTH=true and not production)
    """
    settings = get_settings()

    # JWT validation
    if authorization and authorization.startswith("Bearer "):
        token = authorization[7:]
        try:
            payload = decode_access_token(token)
            return AuthenticatedUser(
                user_id=payload["sub"],
                email=payload.get("email"),
                is_authenticated=True,
            )
        except jwt.ExpiredSignatureError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.InvalidTokenError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token.",
                headers={"WWW-Authenticate": "Bearer"},
            )

    # Development fallback: X-User-ID header
    is_production = settings.environment.strip().lower() in {
        "production",
        "prod",
    }
    dev_auth_allowed = (
        settings.allow_dev_auth is True
        and not is_production
    )   
    if x_user_id and dev_auth_allowed:
        return AuthenticatedUser(
        user_id=x_user_id,
        email=None,
        is_authenticated=True,
    )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=(
            "Authentication required. Provide either an "
            "Authorization: Bearer <token> header."
        ),
        headers={"WWW-Authenticate": "Bearer"},
    )