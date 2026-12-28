"""Authentication API endpoints."""

from fastapi import APIRouter, Depends, status
from app.database.session import MongoSession

from app.database.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthTokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)
from app.security.dependencies import get_current_user
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: MongoSession = Depends(get_db)) -> AuthTokenResponse:
    return AuthService(db).register(payload)


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: UserLoginRequest, db: MongoSession = Depends(get_db)) -> AuthTokenResponse:
    return AuthService(db).login(payload)


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)
