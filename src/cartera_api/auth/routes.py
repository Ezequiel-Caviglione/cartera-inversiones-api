from datetime import datetime, timezone
from hashlib import sha256
from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg_pool import ConnectionPool

from cartera_api.auth.rate_limit import LoginRateLimiter
from cartera_api.auth.repository import (
    AuthenticatedUser,
    get_active_session_user,
    revoke_session,
)
from cartera_api.auth.schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from cartera_api.auth.service import login_user, register_user
from cartera_api.database import get_pool
from cartera_api.errors import ApiError


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
profile_router = APIRouter(prefix="/api/v1", tags=["profile"])
bearer = HTTPBearer(auto_error=False)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    pool: ConnectionPool = Depends(get_pool),
) -> UserResponse:
    user = register_user(pool, email=str(body.email), password=body.password)
    return UserResponse(id=user.id, email=user.email, role=user.role)


def get_login_rate_limiter(request: Request) -> LoginRateLimiter:
    return request.app.state.login_rate_limiter


@router.post("/login", response_model=TokenResponse)
def login(
    body: LoginRequest,
    request: Request,
    pool: ConnectionPool = Depends(get_pool),
    rate_limiter: LoginRateLimiter = Depends(get_login_rate_limiter),
) -> TokenResponse:
    client_ip = request.client.host if request.client else "unknown"
    return login_user(
        pool,
        rate_limiter,
        email=str(body.email),
        password=body.password,
        client_ip=client_ip,
    )


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ApiError(
            401,
            "invalid_token",
            "Credenciales inválidas.",
            {"WWW-Authenticate": "Bearer"},
        )

    token_digest = sha256(credentials.credentials.encode("utf-8")).digest()
    user = get_active_session_user(
        request.app.state.pool,
        token_digest=token_digest,
        now=datetime.now(timezone.utc),
    )
    if user is None:
        raise ApiError(
            401,
            "invalid_token",
            "Credenciales inválidas.",
            {"WWW-Authenticate": "Bearer"},
        )
    return user


@profile_router.get("/me", response_model=UserResponse)
def me(user: AuthenticatedUser = Depends(get_current_user)) -> UserResponse:
    return UserResponse(id=user.id, email=user.email, role=user.role)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, response_class=Response)
def logout(
    user: AuthenticatedUser = Depends(get_current_user),
    pool: ConnectionPool = Depends(get_pool),
) -> Response:
    revoke_session(pool, token_digest=user.token_digest, now=datetime.now(timezone.utc))
    return Response(status_code=status.HTTP_204_NO_CONTENT)
