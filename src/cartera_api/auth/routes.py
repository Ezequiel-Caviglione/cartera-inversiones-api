from fastapi import APIRouter, Depends, status
from psycopg_pool import ConnectionPool

from cartera_api.auth.schemas import RegisterRequest, UserResponse
from cartera_api.auth.service import register_user
from cartera_api.database import get_pool


router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(
    body: RegisterRequest,
    pool: ConnectionPool = Depends(get_pool),
) -> UserResponse:
    user = register_user(pool, email=str(body.email), password=body.password)
    return UserResponse(id=user.id, email=user.email, role=user.role)
