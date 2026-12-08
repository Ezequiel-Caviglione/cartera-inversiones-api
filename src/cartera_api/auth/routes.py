from fastapi import APIRouter, Depends, Request, status
from psycopg_pool import ConnectionPool

from cartera_api.auth.rate_limit import LoginRateLimiter
from cartera_api.auth.schemas import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from cartera_api.auth.service import login_user, register_user
from cartera_api.database import get_pool


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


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
